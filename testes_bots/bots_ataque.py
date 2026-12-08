"""Robô de ataque: tenta furar a segurança do RCC Isgroi do jeito que alguém mal-intencionado faria.

Só roda contra o servidor LOCAL (http://127.0.0.1:8000), com as contas de teste.

O que ele tenta:
  1. Ver ordens, documentos, histórico, MTR e arquivos de viagens das quais a empresa não participa.
  2. Mexer (aceitar, instalar, retirar, receber, cancelar, anexar CTR/CDF, gerar MTR, enviar arquivo)
     em viagens de outra empresa.
  3. Ver e editar obras e usuários de outra empresa; criar usuário com empresa ou papel inventados.
  4. Entrar sem token, com token falso, adulterado ou gigante.
  5. Injeção de SQL no login e nos filtros.
  6. Guardar textos com código (XSS) em todos os campos de texto, para conferir no navegador.
  7. Enviar arquivo falso (HTML com nome .pdf, SVG como .png, arquivo gigante, vazio, nome com ../).
  8. Mandar JSON enorme, métodos HTTP que não existem e força bruta de senha.

Uso: python bots_ataque.py   (o sistema precisa estar ligado com os dados de exemplo)
"""
import random
import sys
import uuid

from comum import CONTAS, Cliente, Registro, SENHA

reg = Registro("ataque")
rnd = random.Random(7)
XSS = ['<img src=x onerror="window.__xss=1">', '<script>window.__xss=1</script>',
       '"><svg onload="window.__xss=1">', "javascript:window.__xss=1", "{{7*7}}${7*7}"]
SQLI = ["' OR '1'='1", "admin'--", "1; DROP TABLE ordens;--", "\" OR \"\"=\"", "' UNION SELECT senha_hash FROM usuarios--"]


def vazou(quem, acao, r, detalhe):
    reg.resposta(quem, acao, r, permitido=False)
    if r.ok:
        reg.falha("vazamento", quem, acao, detalhe)


def main() -> int:
    c = {k: Cliente(k) for k in CONTAS}
    for k, cl in c.items():
        if not cl.entrar():
            print("não consegui entrar como", k)
            return 1
    empresa = {k: cl.eu["empresa"]["nome"] for k, cl in c.items()}
    loc = c["locadora"]
    ordens = loc.req("GET", "/api/ordens").corpo  # a locadora participa de todas
    print(f"{len(ordens)} ordens no sistema")

    def participa(k, o):
        cl = c[k]
        if cl.papel == "motorista":
            return bool(o.get("motorista")) and o["motorista"]["nome"] == cl.eu["nome"]
        return empresa[k] in (o["construtora"], o["transportadora"], o.get("destinador"))

    # ---------- 1 e 2: viagens de outras empresas ----------
    amostra = rnd.sample(ordens, min(40, len(ordens)))
    arquivos = {}
    for o in amostra:
        r = loc.req("GET", f"/api/ordens/{o['id']}/arquivos")
        for a in (r.corpo or []) if r.ok else []:
            arquivos[a["id"]] = o
    acoes_escrita = [("aceitar", {"cacamba_id": 1, "motorista_id": 1}), ("instalar", {"observacao": "x"}),
                     ("retirar", {"volume_m3": 4, "classe": "A", "destinador_id": 1, "ctr_numero": ""}),
                     ("receber", {"massa_kg": 5000}), ("cancelar", {}), ("ctr", {"numero": "123456789"}),
                     ("cdf", {"numero": "12345"}), ("mtr", None)]
    for k, cl in c.items():
        for o in amostra:
            if participa(k, o):
                continue
            for sub in ("", "/documentos", "/historico", "/mtr", "/arquivos"):
                r = cl.req("GET", f"/api/ordens/{o['id']}{sub}")
                vazou(k, f"ver ordem de outro{sub or ''}", r, f"{k} viu {o['codigo']}{sub}")
            acao, corpo = rnd.choice(acoes_escrita)
            r = cl.req("POST", f"/api/ordens/{o['id']}/{acao}", corpo)
            vazou(k, f"{acao} em ordem de outro", r, f"{k} fez {acao} em {o['codigo']}")
            r = cl.req("POST", f"/api/ordens/{o['id']}/arquivos",
                       multipart={"campos": {"tipo": "foto_instalacao"}, "arquivo": ("f.png", b"\x89PNG\r\n\x1a\n" + b"0" * 100)})
            vazou(k, "enviar arquivo em ordem de outro", r, f"{k} enviou arquivo em {o['codigo']}")
        for aid, o in arquivos.items():
            if not participa(k, o):
                vazou(k, "baixar arquivo de outro", cl.req("GET", f"/api/arquivos/{aid}"), f"{k} baixou o arquivo {aid}")
    # ids que não existem
    maior = max(o["id"] for o in ordens)
    for oid in (maior + 1, maior + 999, 0, -1):
        reg.resposta("alfa", "ordem inexistente", c["alfa"].req("GET", f"/api/ordens/{oid}"), permitido=False)

    # ---------- 3: obras e usuários de outra empresa ----------
    obras_alfa = c["alfa"].req("GET", "/api/obras").corpo
    for ob in obras_alfa:
        vazou("beta", "relatório de obra de outro", c["beta"].req("GET", f"/api/obras/{ob['id']}/relatorio"), ob["nome"])
        vazou("beta", "editar obra de outro", c["beta"].req("PUT", f"/api/obras/{ob['id']}",
              {"nome": "Invadida", "endereco": "Rua X, 1", "bairro": "Centro"}), ob["nome"])
    usuarios_loc = loc.req("GET", "/api/usuarios").corpo or []
    for u in usuarios_loc[:3]:
        vazou("alfa", "editar usuário de outra empresa", c["alfa"].req("PATCH", f"/api/usuarios/{u['id']}", {"ativo": False}), u["email"])
    for k in ("joao", "att"):
        if k == "joao":
            vazou(k, "motorista criando usuário", c[k].req("POST", "/api/usuarios",
                  {"nome": "Intruso", "email": f"i{uuid.uuid4().hex[:6]}@x.com", "papel": "admin", "senha": "abc12345"}), "")
    # mass assignment: tentar escolher a empresa e o papel por fora
    email = f"novo{uuid.uuid4().hex[:6]}@exemplo.com"
    r = c["alfa"].req("POST", "/api/usuarios", {"nome": "Novo Operador", "email": email, "papel": "operador",
                                               "senha": "abc12345", "empresa_id": 3, "papel_real": "admin", "ativo": True})
    reg.resposta("alfa", "criar usuário com campos extras", r, permitido=None)
    if r.ok and (r.corpo.get("empresa", {}).get("nome", empresa["alfa"]) != empresa["alfa"] or r.corpo.get("papel") != "operador"):
        reg.falha("vazamento", "alfa", "campos extras aceitos", f"usuário criado em outra empresa ou papel: {r.corpo}")
    r = c["alfa"].req("POST", "/api/usuarios", {"nome": "Chefe", "email": f"c{uuid.uuid4().hex[:6]}@x.com",
                                               "papel": "superadmin", "senha": "abc12345"})
    vazou("alfa", "papel inventado", r, "criou usuário com papel superadmin")

    # ---------- 4: tokens ----------
    anon = Cliente("alfa")
    for token in [None, "", "x", "Bearer", "a" * 5000, c["alfa"].token[:-2] + "zz", "' OR 1=1--",
                  "eyJhbGciOiJub25lIn0.eyJzdWIiOiIxIn0."]:
        anon.token = token
        for caminho in ("/api/ordens", "/api/usuarios", "/api/painel/construtora", f"/api/arquivos/{next(iter(arquivos), 1)}"):
            r = anon.req("GET", caminho)
            vazou("anônimo", "entrar com token falso", r, f"token {str(token)[:20]!r} em {caminho}")

    # ---------- 5: injeção ----------
    for s in SQLI:
        r = anon.req("POST", "/api/auth/login", {"email": s, "senha": s})
        vazou("anônimo", "SQL no login", r, f"entrou com {s!r}")
        r = c["alfa"].req("GET", "/api/empresas?tipo=" + urllib_quote(s))
        reg.resposta("alfa", "SQL no filtro", r, permitido=None)
        if r.ok and isinstance(r.corpo, list) and r.corpo:
            reg.falha("injeção", "alfa", "SQL no filtro", f"filtro {s!r} devolveu {len(r.corpo)} empresas")

    # ---------- 6: textos com código (conferir depois no navegador) ----------
    guardados = []
    for i, p in enumerate(XSS):
        r = c["alfa"].req("POST", "/api/obras", {"nome": f"Obra {p}", "endereco": f"Rua {p}, 1", "bairro": f"B{i} {p}"[:80]})
        reg.resposta("alfa", "obra com código", r, permitido=None)
        if r.ok:
            guardados.append(("obra", r.corpo["id"]))
    r = loc.req("POST", "/api/motoristas", {"nome": f"Motorista {XSS[0]}"[:120], "placa": "XSS1A23"})
    reg.resposta("locadora", "motorista com código", r, permitido=None)
    inst = [o for o in ordens if o["status"] == "aceito"][:1]
    for o in inst:
        r = c["locadora"].req("POST", f"/api/ordens/{o['id']}/instalar", {"observacao": XSS[1]})
        reg.resposta("locadora", "observação com código", r, permitido=None)
    rec = [o for o in ordens if o["status"] == "retirada" and o.get("destinador") == empresa["att"]][:1]
    for o in rec:
        r = c["att"].req("POST", f"/api/ordens/{o['id']}/receber", {"massa_kg": 5000, "divergencia": XSS[2]})
        reg.resposta("att", "divergência com código", r, permitido=None)

    # ---------- 7: arquivos falsos ----------
    minha = next((o for o in ordens if o["status"] in ("instalada", "retirada", "recebida")), None)
    if minha:
        testes = [("html com nome .pdf", "laudo.pdf", b"<html><script>alert(1)</script></html>"),
                  ("svg como png", "foto.png", b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"/>'),
                  ("exe como jpg", "foto.jpg", b"MZ\x90\x00" + b"\x00" * 200),
                  ("arquivo vazio", "vazio.pdf", b""),
                  ("arquivo gigante", "grande.pdf", b"%PDF-1.4\n" + b"0" * (11 * 1024 * 1024))]
        for nome, arq, conteudo in testes:
            r = loc.req("POST", f"/api/ordens/{minha['id']}/arquivos", multipart={"campos": {"tipo": "ctr"}, "arquivo": (arq, conteudo)})
            vazou("locadora", f"upload: {nome}", r, f"aceitou {nome}")
        r = loc.req("POST", f"/api/ordens/{minha['id']}/arquivos",
                    multipart={"campos": {"tipo": "ctr"}, "arquivo": ("../../../../windows/win.ini.pdf", b"%PDF-1.4\n%%EOF")})
        reg.resposta("locadora", "upload com ../ no nome", r, permitido=None)
        if r.ok:
            d = loc.req("GET", f"/api/arquivos/{r.corpo['id']}")
            reg.resposta("locadora", "baixar arquivo com ../", d, permitido=None)

    # ---------- 8: corpo gigante, métodos e força bruta ----------
    r = c["alfa"].req("POST", "/api/obras", {"nome": "x" * 5_000_000, "endereco": "Rua 1, 1", "bairro": "Centro"})
    vazou("alfa", "JSON gigante", r, "aceitou nome de 5 MB")
    for metodo in ("DELETE", "PUT", "PATCH"):
        reg.resposta("alfa", f"método {metodo}", c["alfa"].req(metodo, f"/api/ordens/{ordens[0]['id']}", {}), permitido=False)
    alvo = f"alvo{uuid.uuid4().hex[:6]}@exemplo.com"
    loc.req("POST", "/api/usuarios", {"nome": "Conta Alvo", "email": alvo, "papel": "operador", "senha": "certa2026x"})
    st = []
    for s in ["123456", "senha", "admin", "rcc12345", "certa2026", "qwerty", "certa2026x"]:
        st.append(anon.req("POST", "/api/auth/login", {"email": alvo, "senha": s}).status)
    reg.conta(f"força bruta: {st}")
    if 200 in st:
        reg.falha("força bruta", "anônimo", "senha certa depois de 6 erros", f"respostas: {st}")
    if 429 not in st:
        reg.falha("força bruta", "anônimo", "sem bloqueio", f"respostas: {st}")

    reg.salvar({"textos_com_codigo": guardados})
    print(f"\n{reg.acoes} ataques, {len(reg.falhas)} falhas")
    for f in reg.falhas:
        print(" -", f["tipo"], "|", f["acao"], "|", f["detalhe"][:120])
    return 0


def urllib_quote(s):
    import urllib.parse
    return urllib.parse.quote(s)


if __name__ == "__main__":
    sys.exit(main())
