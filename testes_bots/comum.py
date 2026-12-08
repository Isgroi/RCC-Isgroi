"""Peças comuns dos robôs testadores: conversa com a API, perfis de teste e checagem de regras.

Os robôs usam o sistema DE VERDADE (http://localhost:8000), como uma pessoa usaria pela tela.
Tudo que quebra uma regra vira uma FALHA registrada em resultados/.
Só usa a biblioteca padrão do Python.
"""
from __future__ import annotations

import json
import random
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path

BASE = "http://127.0.0.1:8000"  # no Windows, "localhost" tenta IPv6 antes e atrasa cada chamada
SENHA = "rcc12345"
PASTA = Path(__file__).resolve().parent / "resultados"

CONTAS = {
    "alfa": ("alfa@exemplo.com", "construtora", "admin"),
    "beta": ("beta@exemplo.com", "construtora", "admin"),
    "locadora": ("locadora@exemplo.com", "transportadora", "admin"),
    "joao": ("joao@exemplo.com", "transportadora", "motorista"),
    "marcos": ("marcos@exemplo.com", "transportadora", "motorista"),
    "paulo": ("paulo@exemplo.com", "transportadora", "motorista"),
    "att": ("att@exemplo.com", "destinador", "admin"),
    "usina": ("usina@exemplo.com", "destinador", "admin"),
}

# Quem PODE fazer cada ação (tipo de empresa, papéis). Se alguém fora disso conseguir (2xx), é falha.
PERMITIDO = {
    "criar_pedido": ("construtora", {"admin", "operador"}),
    "aceitar": ("transportadora", {"admin", "operador"}),
    "instalar": ("transportadora", {"admin", "operador", "motorista"}),
    "retirar": ("transportadora", {"admin", "operador", "motorista"}),
    "receber": ("destinador", {"admin", "operador"}),
    "cancelar": (("construtora", "transportadora"), {"admin", "operador"}),
    "ctr": ("transportadora", {"admin", "operador", "motorista"}),
    "cdf": ("destinador", {"admin", "operador"}),
    "mtr": ("construtora", {"admin", "operador"}),
    "criar_obra": ("construtora", {"admin", "operador"}),
    "criar_cacamba": ("transportadora", {"admin", "operador"}),
    "criar_motorista": ("transportadora", {"admin", "operador"}),
    "criar_usuario": (("construtora", "transportadora", "destinador"), {"admin"}),
    "manutencao": ("transportadora", {"admin", "operador"}),
}

ATIVOS = {"aceito", "instalada", "retirada"}
DOCS: dict[int, tuple] = {}  # último CTR/CDF visto por ordem
ORDEM_STATUS = ["solicitado", "aceito", "instalada", "retirada", "recebida"]


class Resposta:
    def __init__(self, status: int, corpo, ms: float):
        self.status, self.corpo, self.ms = status, corpo, ms

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300


class Cliente:
    def __init__(self, apelido: str):
        self.apelido = apelido
        self.email, self.tipo, self.papel = CONTAS[apelido]
        self.token: str | None = None
        self.eu: dict = {}

    def req(self, metodo: str, caminho: str, corpo=None, multipart=None) -> Resposta:
        cab = {}
        dados = None
        if multipart:
            fronteira = uuid.uuid4().hex
            partes = []
            for k, v in multipart.get("campos", {}).items():
                partes.append(f'--{fronteira}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
            nome, conteudo = multipart["arquivo"]
            partes.append(f'--{fronteira}\r\nContent-Disposition: form-data; name="arquivo"; filename="{nome}"\r\n'
                          f'Content-Type: application/octet-stream\r\n\r\n'.encode() + conteudo + b"\r\n")
            partes.append(f"--{fronteira}--\r\n".encode())
            dados = b"".join(partes)
            cab["Content-Type"] = f"multipart/form-data; boundary={fronteira}"
        elif corpo is not None:
            dados = json.dumps(corpo).encode()
            cab["Content-Type"] = "application/json"
        if self.token:
            cab["Authorization"] = "Bearer " + self.token
        r = urllib.request.Request(BASE + caminho, data=dados, method=metodo, headers=cab)
        t0 = time.time()
        try:
            with urllib.request.urlopen(r, timeout=60) as resp:
                bruto = resp.read()
                st = resp.status
        except urllib.error.HTTPError as e:
            bruto, st = e.read(), e.code
        except Exception as e:  # noqa: BLE001  (servidor caiu, conexão recusada)
            return Resposta(0, {"detail": f"sem resposta: {e}"}, (time.time() - t0) * 1000)
        try:
            c = json.loads(bruto.decode("utf-8")) if bruto else None
        except ValueError:
            c = bruto[:200]
        return Resposta(st, c, (time.time() - t0) * 1000)

    def entrar(self) -> bool:
        r = self.req("POST", "/api/auth/login", {"email": self.email, "senha": SENHA})
        if r.ok:
            self.token = r.corpo["token"]
            self.eu = r.corpo["usuario"]
        return r.ok

    def pode(self, acao: str) -> bool:
        tipos, papeis = PERMITIDO[acao]
        tipos = (tipos,) if isinstance(tipos, str) else tipos
        return self.tipo in tipos and self.papel in papeis


class Registro:
    """Junta falhas, avisos e estatísticas de uma rodada de robôs."""

    def __init__(self, nome: str):
        self.nome = nome
        self.inicio = datetime.now()
        self.falhas: list[dict] = []
        self.chaves: set[str] = set()
        self.contagem: dict[str, int] = {}
        self.lentas: list[dict] = []
        self.acoes = 0

    def conta(self, chave: str) -> None:
        self.contagem[chave] = self.contagem.get(chave, 0) + 1

    def falha(self, tipo: str, quem: str, acao: str, detalhe: str, prova=None) -> None:
        chave = f"{tipo}|{acao}|{detalhe[:80]}"
        if chave in self.chaves:  # mesma falha de novo: só conta
            self.conta("repetida:" + tipo)
            return
        self.chaves.add(chave)
        self.falhas.append({"tipo": tipo, "quem": quem, "acao": acao, "detalhe": detalhe,
                            "prova": prova, "quando": datetime.now().isoformat(timespec="seconds")})
        print(f"  FALHA [{tipo}] {quem} / {acao}: {detalhe}", flush=True)

    def resposta(self, quem: str, acao: str, r: Resposta, permitido: bool | None, corpo_enviado=None) -> None:
        self.acoes += 1
        self.conta(f"{acao}:{r.status}")
        if r.status == 0:
            self.falha("servidor fora do ar", quem, acao, str(r.corpo), corpo_enviado)
        elif r.status >= 500:
            self.falha("erro do servidor (500)", quem, acao, f"HTTP {r.status}: {str(r.corpo)[:300]}", corpo_enviado)
        elif permitido is False and r.ok:
            self.falha("permissão furada", quem, acao, "conseguiu fazer algo que o perfil dele não pode", corpo_enviado)
        elif r.status == 422 and isinstance(r.corpo, dict) and isinstance(r.corpo.get("detail"), list):
            self.conta("mensagem técnica (422)")
        if r.ms > 2000:
            self.lentas.append({"quem": quem, "acao": acao, "ms": round(r.ms)})

    def salvar(self, extra: dict | None = None) -> Path:
        PASTA.mkdir(exist_ok=True)
        dados = {"nome": self.nome, "inicio": self.inicio.isoformat(timespec="seconds"),
                 "fim": datetime.now().isoformat(timespec="seconds"), "acoes": self.acoes,
                 "falhas": self.falhas, "contagem": self.contagem, "lentas": self.lentas[:50], **(extra or {})}
        (PASTA / f"{self.nome}.json").write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
        linhas = [f"# Robôs: {self.nome}", "", f"- Ações feitas: {self.acoes}", f"- Falhas diferentes: {len(self.falhas)}",
                  f"- Respostas lentas (mais de 2 s): {len(self.lentas)}", ""]
        por_tipo: dict[str, list] = {}
        for f in self.falhas:
            por_tipo.setdefault(f["tipo"], []).append(f)
        for tipo, fs in por_tipo.items():
            linhas += [f"## {tipo} ({len(fs)})", ""]
            for f in fs:
                linhas.append(f"- **{f['acao']}** por {f['quem']}: {f['detalhe']}")
                if f.get("prova") is not None:
                    linhas.append(f"  - enviado: `{json.dumps(f['prova'], ensure_ascii=False)[:300]}`")
            linhas.append("")
        if not self.falhas:
            linhas.append("Nenhuma falha encontrada nesta rodada.")
        (PASTA / f"{self.nome}.md").write_text("\n".join(linhas), encoding="utf-8")
        return PASTA / f"{self.nome}.md"


def chave(numero):
    """Mesma regra do servidor (app/dominio/auditoria.py): só letras e números, sem zeros à esquerda."""
    if not numero:
        return None
    import re
    return re.sub(r"[^A-Z0-9]", "", str(numero).upper()).lstrip("0") or None


def checar_regras(clientes: dict[str, Cliente], reg: Registro, historico: dict[int, int]) -> None:
    """Regras que precisam valer SEMPRE, não importa o que os robôs façam."""
    loc = clientes["locadora"]
    r = loc.req("GET", "/api/ordens")
    if not r.ok:
        reg.falha("regra quebrada", "locadora", "listar ordens", f"HTTP {r.status}")
        return
    ordens = r.corpo
    # 1. uma caçamba não pode estar em duas viagens ativas
    em_uso: dict[int, list[str]] = {}
    for o in ordens:
        if o["status"] in ATIVOS and o["cacamba_id"]:
            em_uso.setdefault(o["cacamba_id"], []).append(o["codigo"])
    for cid, cods in em_uso.items():
        if len(cods) > 1:
            reg.falha("regra quebrada", "sistema", "caçamba em duas viagens", f"caçamba {cid} ativa em {cods}")
    for o in ordens:
        cod = o["codigo"]
        # 2. campos obrigatórios por etapa
        if o["status"] in ATIVOS | {"recebida"} and (not o["cacamba"] or not o["motorista"]):
            reg.falha("regra quebrada", "sistema", "ordem sem caçamba/motorista", f"{cod} em {o['status']}")
        if o["status"] in ("retirada", "recebida") and (not o["destinador"] or not o["volume_m3"]):
            reg.falha("regra quebrada", "sistema", "retirada sem destino/volume", cod)
        # 3. "comprovada" coerente
        deve = o["status"] == "recebida" and bool(o["ctr_numero"]) and (not o["mtr_exigido"] or bool(o["mtr_numero"]))
        if o["comprovada"] != deve:
            reg.falha("regra quebrada", "sistema", "comprovada incoerente", f"{cod}: comprovada={o['comprovada']}")
        # 4b. número de documento oficial não muda sem uma correção registrada
        antes = DOCS.get(o["id"])
        agora = (o["ctr_numero"], o.get("cdf_numero"))
        if antes:
            for i, sigla in ((0, "ctr"), (1, "cdf")):
                if antes[i] and agora[i] != antes[i]:
                    tipos = [e["tipo"] for e in o["eventos"]]
                    if f"{sigla}_corrigido" not in tipos:
                        reg.falha("regra quebrada", "sistema", f"{sigla.upper()} trocado sem correção",
                                  f"{cod}: {antes[i]} -> {agora[i]}")
        DOCS[o["id"]] = agora
        # 4. histórico nunca encolhe
        n = len(o["eventos"])
        if n < historico.get(o["id"], 0):
            reg.falha("regra quebrada", "sistema", "histórico apagado", f"{cod}: {historico[o['id']]} -> {n} eventos")
        historico[o["id"]] = max(n, historico.get(o["id"], 0))
    # 7. o mesmo CTR ou MTR não aparece em duas viagens (nem escrito de outro jeito)
    for campo in ("ctr_numero", "mtr_numero"):
        vistos: dict[str, str] = {}
        for o in ordens:
            k = chave(o.get(campo))
            if k and k in vistos:
                reg.falha("regra quebrada", "sistema", f"{campo[:3].upper()} repetido",
                          f"{o[campo]} em {vistos[k]} e {o['codigo']}")
            elif k:
                vistos[k] = o["codigo"]
    # 8. um CDF só junta viagens da mesma construtora para o mesmo destino
    cdfs: dict[str, tuple] = {}
    for o in ordens:
        k = chave(o.get("cdf_numero"))
        if not k:
            continue
        par = (o["construtora"], o["destinador"])
        if k in cdfs and cdfs[k][0] != par:
            reg.falha("regra quebrada", "sistema", "CDF misturando geradores ou destinos",
                      f"{o['cdf_numero']} em {cdfs[k][1]} e {o['codigo']}")
        cdfs.setdefault(k, (par, o["codigo"]))
    # 9. o lacre do histórico confere (amostra de viagens a cada checagem)
    for o in random.sample(ordens, min(4, len(ordens))):
        rh = loc.req("GET", f"/api/ordens/{o['id']}/historico")
        if rh.ok and not rh.corpo.get("integro"):
            reg.falha("regra quebrada", "sistema", "lacre do histórico não confere", o["codigo"])
    # 5. situação da caçamba bate com as ordens
    rc = loc.req("GET", "/api/cacambas")
    if rc.ok:
        for c in rc.corpo:
            if c["situacao"] in ("na_obra", "prazo_vencido", "reservada", "em_transporte") and not c["ordem_id"]:
                reg.falha("regra quebrada", "sistema", "situação da caçamba", f"{c['codigo']} {c['situacao']} sem ordem")
    # 6. isolamento: cada construtora e cada motorista só vê o que é seu
    for ap in ("alfa", "beta"):
        cli = clientes[ap]
        rr = cli.req("GET", "/api/ordens")
        if rr.ok:
            nome = cli.eu.get("empresa", {}).get("nome")
            for o in rr.corpo:
                if o["construtora"] != nome:
                    reg.falha("vazamento de dados", ap, "ver ordem de outra construtora", o["codigo"])
    for ap in ("joao", "marcos", "paulo"):
        cli = clientes[ap]
        rr = cli.req("GET", "/api/ordens")
        if rr.ok:
            for o in rr.corpo:
                if not o["motorista"] or o["motorista"]["id"] != cli.eu.get("motorista_id"):
                    reg.falha("vazamento de dados", ap, "ver viagem de outro motorista", o["codigo"])


def jpeg(n: int = 64) -> bytes:
    return b"\xff\xd8\xff\xe0" + random.randbytes(n)


def pdf(n: int = 64) -> bytes:
    return b"%PDF-1.4\n" + random.randbytes(n)
