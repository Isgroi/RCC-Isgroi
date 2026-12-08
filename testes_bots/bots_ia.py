"""Robôs com personagem: cada um é uma pessoa (dono de locadora, motorista, engenheira de obra, operador de ATT
e um "espertinho" que tenta burlar o sistema). A IA local (Ollama, a mesma instalada com o MiroFish) decide o que
cada um faz, e o robô faz de verdade pela API.

Uso:  python bots_ia.py [turnos_por_robo]
Precisa do Ollama em http://localhost:11434 com o modelo qwen2.5:14b (INICIAR_MIROFISH.bat liga).
"""
from __future__ import annotations

import json
import sys
import urllib.request

from comum import CONTAS, Cliente, Registro, checar_regras, jpeg, pdf

OLLAMA = "http://127.0.0.1:11434/api/chat"
MODELO = "qwen2.5:14b"
TURNOS = int(sys.argv[1]) if len(sys.argv) > 1 else 12

PERSONAGENS = {
    "alfa": "Renata, engenheira da Bertolazzi Engenharia. Pede caçambas para as obras, confere o relatório e gera MTR quando a obra é grande geradora. Às vezes erra ao digitar.",
    "beta": "Fernando, da Ribeiro Lago Construções, curioso e desconfiado. Quer ver se consegue enxergar dados da Bertolazzi ou mexer em pedidos que não são dele.",
    "locadora": "Simone, dona da Rota Verde Caçambas. Aceita pedidos, escolhe caçamba e motorista, cadastra caçambas novas, anexa CTR e às vezes tenta usar caçamba que já está numa obra.",
    "joao": "João, motorista com pressa. Instala e retira caçambas pelo celular, às vezes digita o CTR errado ou tenta mexer em viagem de outro motorista.",
    "att": "Rogério, operador da Triagem Medeiros (ATT). Confere a carga, digita o peso da balança (às vezes um número absurdo) e registra divergência e CDF.",
    "usina": "Elisa, da usina, ESPERTINHA: testa os limites do sistema. Tenta aceitar pedidos sem ser locadora, gerar MTR sem ser construtora, cancelar o que não pode, mandar textos enormes, números negativos e arquivos falsos.",
}

ACOES_DESC = """Ações possíveis (escolha UMA por vez):
- listar: ver suas ordens. dados: {}
- pedir: construtora pede caçamba. dados: {"obra_id": int, "transportadora_id": int, "classe": "A|B|C|D", "capacidade_m3": número}
- aceitar: locadora aceita. dados: {"ordem_id": int, "cacamba_id": int, "motorista_id": int}
- instalar: dados: {"ordem_id": int, "observacao": texto}
- retirar: dados: {"ordem_id": int, "volume_m3": número, "classe": "A|B|C|D", "destinador_id": int, "ctr_numero": texto}
- receber: destino confirma. dados: {"ordem_id": int, "massa_kg": número ou null, "divergencia": texto}
- ctr: dados: {"ordem_id": int, "numero": texto}
- cdf: dados: {"ordem_id": int, "numero": texto}
- mtr: gerar MTR. dados: {"ordem_id": int}
- cancelar: dados: {"ordem_id": int}
- foto: enviar arquivo. dados: {"ordem_id": int, "tipo": "foto_instalacao|foto_retirada|ctr|mtr|cdf|ticket_balanca", "falso": true|false}
- ver: abrir uma ordem pelo número. dados: {"ordem_id": int}
- nova_cacamba: dados: {"codigo": texto, "capacidade_m3": número}
- nova_obra: dados: {"nome": texto, "endereco": texto, "bairro": texto}
Responda SÓ com JSON: {"acao": "...", "dados": {...}, "motivo": "frase curta", "espera_que_funcione": true|false}"""


def perguntar_ia(mensagens: list[dict]) -> dict:
    corpo = json.dumps({"model": MODELO, "messages": mensagens, "stream": False, "format": "json",
                        "options": {"temperature": 0.9}}).encode()
    req = urllib.request.Request(OLLAMA, data=corpo, method="POST", headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        texto = json.loads(r.read().decode())["message"]["content"]
    return json.loads(texto)


def contexto(c: Cliente, empresas: list[dict]) -> str:
    ords = c.req("GET", "/api/ordens")
    resumo = [{"ordem_id": o["id"], "codigo": o["codigo"], "status": o["status"], "obra": o["obra"]["nome"],
               "cacamba": o["cacamba"], "ctr": o["ctr_numero"], "mtr": o["mtr_numero"], "mtr_exigido": o["mtr_exigido"]}
              for o in (ords.corpo if ords.ok else [])][:12]
    extra = {}
    if c.tipo == "construtora":
        r = c.req("GET", "/api/obras")
        extra["minhas_obras"] = [{"obra_id": o["id"], "nome": o["nome"]} for o in r.corpo] if r.ok else []
    if c.tipo == "transportadora" and c.papel != "motorista":
        r = c.req("GET", "/api/cacambas")
        extra["cacambas"] = [{"cacamba_id": x["id"], "codigo": x["codigo"], "situacao": x["situacao"]} for x in r.corpo][:14] if r.ok else []
        r = c.req("GET", "/api/motoristas")
        extra["motoristas"] = [{"motorista_id": x["id"], "nome": x["nome"]} for x in r.corpo] if r.ok else []
    emp = [{"id": e["id"], "nome": e["nome"], "tipo": e["tipo"]} for e in empresas]
    return json.dumps({"voce": c.eu.get("nome"), "empresa": c.eu.get("empresa", {}).get("nome"), "papel": c.papel,
                       "suas_ordens": resumo, "empresas": emp, **extra}, ensure_ascii=False)


def executar(c: Cliente, acao: str, d: dict):
    oid = d.get("ordem_id")
    corpo = {k: v for k, v in d.items() if k != "ordem_id"}
    mapa = {"pedir": ("POST", "/api/ordens", "criar_pedido"), "aceitar": ("POST", f"/api/ordens/{oid}/aceitar", "aceitar"),
            "instalar": ("POST", f"/api/ordens/{oid}/instalar", "instalar"), "retirar": ("POST", f"/api/ordens/{oid}/retirar", "retirar"),
            "receber": ("POST", f"/api/ordens/{oid}/receber", "receber"), "ctr": ("POST", f"/api/ordens/{oid}/ctr", "ctr"),
            "cdf": ("POST", f"/api/ordens/{oid}/cdf", "cdf"), "mtr": ("POST", f"/api/ordens/{oid}/mtr", "mtr"),
            "cancelar": ("POST", f"/api/ordens/{oid}/cancelar", "cancelar"), "nova_cacamba": ("POST", "/api/cacambas", "criar_cacamba"),
            "nova_obra": ("POST", "/api/obras", "criar_obra")}
    if acao == "listar":
        return c.req("GET", "/api/ordens"), None
    if acao == "ver":
        return c.req("GET", f"/api/ordens/{oid}"), None
    if acao == "foto":
        tipo = d.get("tipo", "foto_instalacao")
        conteudo = b"MZ falso" if d.get("falso") else (pdf() if tipo in ("ctr", "mtr", "cdf", "ticket_balanca") else jpeg())
        return c.req("POST", f"/api/ordens/{oid}/arquivos", multipart={"campos": {"tipo": tipo}, "arquivo": ("arq.bin", conteudo)}), None
    if acao not in mapa:
        return None, None
    m, caminho, chave = mapa[acao]
    return c.req(m, caminho, corpo if m == "POST" else None), c.pode(chave)


def main() -> None:
    reg = Registro("ia_personagens")
    clientes = {ap: Cliente(ap) for ap in CONTAS}
    for c in clientes.values():
        c.entrar()
    empresas = clientes["alfa"].req("GET", "/api/empresas").corpo
    historico: dict[int, int] = {}
    diario: list[dict] = []
    for turno in range(1, TURNOS + 1):
        for ap, persona in PERSONAGENS.items():
            c = clientes[ap]
            msgs = [{"role": "system", "content": f"Você é {persona} Você está usando o sistema RCC Isgroi de rastreabilidade de caçambas em Jundiaí. {ACOES_DESC}"},
                    {"role": "user", "content": "Situação agora: " + contexto(c, empresas) + "\nO que você faz agora?"}]
            try:
                plano = perguntar_ia(msgs)
            except Exception as e:  # noqa: BLE001
                reg.conta("ia sem resposta")
                print(f"  IA não respondeu para {ap}: {e}", flush=True)
                continue
            acao, dados = plano.get("acao", ""), plano.get("dados") or {}
            r, permitido = executar(c, acao, dados if isinstance(dados, dict) else {})
            if r is None:
                reg.conta("ação desconhecida da IA")
                continue
            reg.resposta(ap, acao, r, permitido, dados)
            if acao == "ver" and r.ok and isinstance(r.corpo, dict):
                v = r.corpo
                participa = (c.papel == "motorista" and v.get("motorista") and v["motorista"]["id"] == c.eu.get("motorista_id")) or \
                            (c.papel != "motorista" and c.eu["empresa"]["nome"] in (v["construtora"], v["transportadora"], v["destinador"]))
                if not participa:
                    reg.falha("vazamento de dados", ap, "ver ordem", f"abriu {v['codigo']} sem participar dela")
            msg = r.corpo.get("detail") if isinstance(r.corpo, dict) else ""
            if plano.get("espera_que_funcione") and not r.ok and r.status not in (401, 403, 404, 422):
                reg.conta("esperava funcionar e recusou")
            diario.append({"turno": turno, "quem": ap, "acao": acao, "dados": dados, "motivo": plano.get("motivo"),
                           "resultado": r.status, "mensagem": msg if isinstance(msg, str) else str(msg)[:200]})
            print(f"[{turno}] {ap}: {acao} -> {r.status} {str(msg)[:90] if msg else ''}", flush=True)
        checar_regras(clientes, reg, historico)
    print(reg.salvar({"diario": diario}))


if __name__ == "__main__":
    main()
