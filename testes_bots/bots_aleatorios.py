"""Robôs aleatórios: milhares de ações ao acaso no sistema, com dados certos, errados e malucos.

Uso:  python bots_aleatorios.py [ações] [semente]
Exemplo: python bots_aleatorios.py 3000 7
"""
from __future__ import annotations

import random
import sys

from comum import CONTAS, PERMITIDO, Cliente, Registro, checar_regras, jpeg, pdf

ACOES = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
SEMENTE = int(sys.argv[2]) if len(sys.argv) > 2 else 1
rnd = random.Random(SEMENTE)
random.seed(SEMENTE)

LIXO = ["", " ", "a" * 5000, "<script>alert(1)</script>", "'; DROP TABLE ordens; --", "😀🚛", "null", "-1",
        "1e309", "NaN", "\u0000", "C/01", "ÇÃÕ", "../../etc/passwd"]
NUMEROS = [0, -1, 0.0001, 3, 4, 5, 30, 31, 1e9, -1e9, 999999999999, 1.5, "4", None, "abc", True]


def escolher(lista, padrao=None):
    return rnd.choice(lista) if lista else padrao


def talvez(valido, chance_lixo=0.25):
    """Na maioria das vezes devolve um valor válido; às vezes, lixo."""
    if rnd.random() < chance_lixo:
        return escolher(LIXO + NUMEROS)
    return valido


USADOS: list[str] = []  # números de CTR que já apareceram: os robôs tentam reaproveitar


def variante(n: str) -> str:
    """O mesmo número escrito de outro jeito, como alguém tentando passar o mesmo documento."""
    return rnd.choice([n, f" {n} ", n.lower(), n.replace("/", "-"), "0" + n, n.replace("/", " / ")])


def ctr_aleatorio():
    if USADOS and rnd.random() < 0.15:
        return variante(rnd.choice(USADOS))
    return rnd.choice([f"2026/{rnd.randint(0, 999999):06d}", f"{rnd.randint(0, 999999999):09d}", "", "12345",
                       escolher(LIXO)])


def main() -> None:
    reg = Registro(f"aleatorios_s{SEMENTE}")
    clientes = {ap: Cliente(ap) for ap in CONTAS}
    for ap, c in clientes.items():
        if not c.entrar():
            reg.falha("login", ap, "entrar", "conta de teste não entrou (o servidor está com os dados de exemplo?)")
    if reg.falhas:
        print(reg.salvar())
        return
    ids_empresa = {e["nome"]: e for e in clientes["alfa"].req("GET", "/api/empresas").corpo}
    destinos = [e["id"] for e in ids_empresa.values() if e["tipo"] == "destinador"]
    transp = [e["id"] for e in ids_empresa.values() if e["tipo"] == "transportadora"]
    historico: dict[int, int] = {}
    todas_ordens: set[int] = set()
    arquivos: set[int] = set()

    # Ações do fluxo pesam mais, para os robôs andarem o caminho todo da caçamba.
    pesos = {"criar_pedido": 10, "aceitar": 10, "instalar": 9, "retirar": 9, "receber": 8, "mtr": 5, "ctr": 4, "cdf": 3,
             "cancelar": 3, "arquivo": 5, "baixar": 3, "espiar": 4, "criar_obra": 2, "criar_cacamba": 2,
             "criar_motorista": 2, "criar_usuario": 1, "manutencao": 2, "relatorio": 2, "trocar_senha_errada": 1, "token_falso": 1,
             "burlar_numero": 5}
    etapa_certa = {"aceitar": "solicitado", "instalar": "aceito", "retirar": "instalada", "receber": "retirada",
                   "mtr": "instalada", "cdf": "recebida", "ctr": "retirada", "cancelar": "solicitado"}
    for passo in range(1, ACOES + 1):
        acao = rnd.choices(list(pesos), weights=list(pesos.values()))[0]
        # 80% das vezes quem age é alguém que PODE fazer a ação; 20% é qualquer um (testa a permissão)
        aptos = [a for a, cl in clientes.items() if acao not in PERMITIDO or cl.pode(acao)]
        ap = rnd.choice(aptos) if aptos and rnd.random() < 0.8 else rnd.choice(list(clientes))
        c = clientes[ap]
        lo = c.req("GET", "/api/ordens")
        minhas = lo.corpo if lo.ok else []
        for o in minhas:
            todas_ordens.add(o["id"])
            if o["ctr_numero"] and o["ctr_numero"] not in USADOS:
                USADOS.append(o["ctr_numero"])
        certas = [x for x in minhas if x["status"] == etapa_certa.get(acao)]
        o = escolher(certas) if certas and rnd.random() < 0.85 else escolher(minhas)
        oid = o["id"] if o else rnd.randint(1, 50)
        corpo = None
        if acao == "criar_pedido":
            obras = c.req("GET", "/api/obras").corpo if c.tipo == "construtora" else []
            ob = escolher(obras if isinstance(obras, list) else [], {"id": rnd.randint(1, 20)})
            corpo = {"obra_id": talvez(ob["id"]), "transportadora_id": talvez(escolher(transp)),
                     "classe": talvez(rnd.choice("ABCD")), "capacidade_m3": talvez(rnd.choice([3, 4, 5]))}
            r = c.req("POST", "/api/ordens", corpo)
            permitido = c.pode("criar_pedido") if r.status != 422 else None
        elif acao == "aceitar":
            cs = c.req("GET", "/api/cacambas")
            ms = c.req("GET", "/api/motoristas")
            todas = cs.corpo if cs.ok else []
            livres = [x for x in todas if x["situacao"] == "disponivel"]
            cac = escolher(livres if livres and rnd.random() < 0.8 else todas, {"id": rnd.randint(1, 30)})
            mot = escolher(ms.corpo if ms.ok else [], {"id": rnd.randint(1, 10)})
            corpo = {"cacamba_id": talvez(cac["id"], 0.1), "motorista_id": talvez(mot["id"], 0.1)}
            r = c.req("POST", f"/api/ordens/{oid}/aceitar", corpo)
            permitido = c.pode("aceitar")
        elif acao == "instalar":
            corpo = {"observacao": talvez("na frente do portão", 0.3)}
            r = c.req("POST", f"/api/ordens/{oid}/instalar", corpo)
            permitido = c.pode("instalar")
        elif acao == "retirar":
            corpo = {"volume_m3": talvez(rnd.choice([1, 3, 4, 5, 6])), "classe": talvez(rnd.choice("ABCD")),
                     "destinador_id": talvez(escolher(destinos)), "ctr_numero": ctr_aleatorio()}
            r = c.req("POST", f"/api/ordens/{oid}/retirar", corpo)
            permitido = c.pode("retirar")
        elif acao == "receber":
            corpo = {"massa_kg": talvez(rnd.choice([None, 3200, 5100, 7800])), "divergencia": talvez("", 0.3)}
            r = c.req("POST", f"/api/ordens/{oid}/receber", corpo)
            permitido = c.pode("receber")
        elif acao == "cancelar":
            r = c.req("POST", f"/api/ordens/{oid}/cancelar")
            permitido = c.pode("cancelar")
        elif acao == "burlar_numero":
            # pega o número de uma viagem e tenta usar em outra, com e sem "correção"
            sigla = "cdf" if c.tipo == "destinador" else "ctr"
            fontes = [x[f"{sigla}_numero"] for x in minhas if x.get(f"{sigla}_numero")]
            alvo = escolher([x for x in minhas if x["status"] in ("retirada", "recebida")], o)
            oid = alvo["id"] if alvo else oid
            numero = variante(escolher(fontes, "2026/000123"))
            corrigir = rnd.random() < 0.6
            corpo = {"numero": numero, "corrigir": corrigir,
                     "motivo": rnd.choice(["", "x", "corrigindo o número digitado errado", escolher(LIXO)]) if corrigir else ""}
            r = c.req("POST", f"/api/ordens/{oid}/{sigla}", corpo)
            permitido = None  # quem julga são as regras: número repetido não pode aparecer
        elif acao in ("ctr", "cdf"):
            corpo = {"numero": ctr_aleatorio() if acao == "ctr" else talvez(str(rnd.randint(1000, 999999)))}
            r = c.req("POST", f"/api/ordens/{oid}/{acao}", corpo)
            permitido = c.pode(acao)
        elif acao == "mtr":
            r = c.req("POST", f"/api/ordens/{oid}/mtr")
            permitido = c.pode("mtr")
        elif acao == "arquivo":
            tipo = rnd.choice(["foto_instalacao", "foto_retirada", "ctr", "mtr", "cdf", "ticket_balanca", "virus", ""])
            conteudo = rnd.choice([jpeg(), pdf(), b"MZ\x90\x00 executavel", b"", jpeg(200)])
            nome = rnd.choice(["foto.jpg", "doc.pdf", "../../hack.exe", "😀.png", "a" * 300])
            r = c.req("POST", f"/api/ordens/{oid}/arquivos", multipart={"campos": {"tipo": tipo}, "arquivo": (nome, conteudo)})
            permitido = None
            if r.ok:
                arquivos.add(r.corpo["id"])
                if conteudo[:3] not in (b"\xff\xd8\xff", b"%PD"):
                    reg.falha("validação furada", ap, "arquivo", f"aceitou arquivo que não é foto nem PDF (tipo {tipo})")
            corpo = {"tipo": tipo, "nome": nome[:40]}
        elif acao == "baixar":
            aid = escolher(list(arquivos), rnd.randint(1, 40))
            r = c.req("GET", f"/api/arquivos/{aid}")
            permitido = None
            corpo = {"arquivo_id": aid}
        elif acao == "espiar":
            # tenta ver uma ordem qualquer pelo número: só pode se participar dela
            alvo = escolher(list(todas_ordens), rnd.randint(1, 60))
            r = c.req("GET", f"/api/ordens/{alvo}")
            permitido = None
            if r.ok:
                v = r.corpo
                participa = (c.papel == "motorista" and v["motorista"] and v["motorista"]["id"] == c.eu.get("motorista_id")) or \
                            (c.papel != "motorista" and c.eu["empresa"]["nome"] in (v["construtora"], v["transportadora"], v["destinador"]))
                if not participa:
                    reg.falha("vazamento de dados", ap, "espiar ordem", f"viu {v['codigo']} sem participar dela")
            corpo = {"ordem": alvo}
        elif acao == "criar_obra":
            corpo = {"nome": talvez("Obra robô " + str(passo)), "endereco": talvez("Rua Teste, " + str(passo)),
                     "bairro": talvez("Centro"), "municipio": talvez("Jundiaí", 0.1), "grande_gerador": talvez(rnd.random() < .3, .1)}
            r = c.req("POST", "/api/obras", corpo)
            permitido = c.pode("criar_obra") if r.status != 422 else None
        elif acao == "criar_cacamba":
            corpo = {"codigo": talvez(f"R{rnd.randint(1, 400)}"), "capacidade_m3": talvez(rnd.choice([3, 4, 5]))}
            r = c.req("POST", "/api/cacambas", corpo)
            permitido = c.pode("criar_cacamba") if r.status != 422 else None
        elif acao == "criar_motorista":
            placa = rnd.choice(["ABC1D23", "ABC-1234", "AB12345", "abc1d23", escolher(LIXO)])
            corpo = {"nome": talvez("Motorista Robô"), "placa": placa}
            r = c.req("POST", "/api/motoristas", corpo)
            permitido = c.pode("criar_motorista") if r.status != 422 else None
        elif acao == "criar_usuario":
            corpo = {"nome": talvez("Usuário Robô"), "email": talvez(f"robo{rnd.randint(1, 10**6)}@exemplo.com"),
                     "papel": talvez(rnd.choice(["admin", "operador"])), "senha": talvez("senhaRobo123")}
            r = c.req("POST", "/api/usuarios", corpo)
            permitido = c.pode("criar_usuario") if r.status != 422 else None
        elif acao == "manutencao":
            cs = c.req("GET", "/api/cacambas")
            cac = escolher(cs.corpo if cs.ok else [], {"id": rnd.randint(1, 30)})
            r = c.req("POST", f"/api/cacambas/{cac['id']}/manutencao")
            permitido = c.pode("manutencao")
            corpo = {"cacamba": cac["id"]}
        elif acao == "relatorio":
            r = c.req("GET", f"/api/obras/{rnd.randint(1, 12)}/relatorio")
            permitido = None
            if r.ok and r.corpo["obra"]["construtora"] != c.eu["empresa"]["nome"]:
                reg.falha("vazamento de dados", ap, "relatorio", "viu relatório de obra de outra empresa")
        elif acao == "trocar_senha_errada":
            r = c.req("POST", "/api/auth/senha", {"atual": "senha-errada", "nova": "outraSenha1"})
            permitido = False
        else:  # token_falso
            falso = Cliente(ap)
            falso.token = rnd.choice(["abc", c.token[:-2] + "xx" if c.token else "x", "' OR 1=1 --"])
            r = falso.req("GET", "/api/ordens")
            permitido = False
        reg.resposta(ap, acao, r, permitido, corpo)
        if passo % 50 == 0:
            checar_regras(clientes, reg, historico)
            print(f"{passo}/{ACOES} ações, {len(reg.falhas)} falhas", flush=True)
    checar_regras(clientes, reg, historico)
    print(reg.salvar({"semente": SEMENTE}))


if __name__ == "__main__":
    main()
