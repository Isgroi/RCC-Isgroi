"""Teste de carga e de corrida: muita gente usando ao mesmo tempo.

Parte 1, corridas (o que mais quebra sistema de verdade):
  - 20 pessoas aceitam 20 pedidos diferentes, todas com a MESMA caçamba, no mesmo instante.
    Só 1 pode conseguir.
  - 10 pessoas aceitam o MESMO pedido ao mesmo tempo, cada uma com uma caçamba. Só 1 pode conseguir.
  - 10 pessoas anexam o MESMO CTR em 10 viagens diferentes ao mesmo tempo. Só 1 pode conseguir.
Parte 2, carga: N usuários simultâneos navegando e trabalhando durante X segundos.
  Mede tempo de resposta (mediana e pior 5%) e erros.

Uso: python carga.py [usuarios=30] [segundos=60]
"""
import random
import statistics
import sys
import threading
import time

from comum import Cliente, Registro

reg = Registro("carga")
trava = threading.Lock()


def ao_mesmo_tempo(funcoes):
    """Solta todas as chamadas juntas (barreira) e devolve as respostas."""
    barreira = threading.Barrier(len(funcoes))
    saida = [None] * len(funcoes)

    def roda(i, f):
        barreira.wait()
        saida[i] = f()
    ts = [threading.Thread(target=roda, args=(i, f)) for i, f in enumerate(funcoes)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return saida


def sessao(apelido):
    c = Cliente(apelido)
    assert c.entrar(), apelido
    return c


def preparar_pedidos(qtd):
    alfa, beta = sessao("alfa"), sessao("beta")
    ids = []
    for i in range(qtd):
        c = alfa if i % 2 else beta
        obra = c.req("GET", "/api/obras").corpo[0]
        emp = {e["tipo"]: e["id"] for e in c.req("GET", "/api/empresas").corpo}
        r = c.req("POST", "/api/ordens", {"obra_id": obra["id"], "transportadora_id": emp["transportadora"],
                                          "classe": "A", "capacidade_m3": 4})
        ids.append(r.corpo["id"])
    return ids


def corrida(nome, respostas, esperado_ok=1):
    ok = sum(1 for r in respostas if r.ok)
    erros = sum(1 for r in respostas if r.status >= 500 or r.status == 0)
    for r in respostas:
        reg.resposta("corrida", nome, r, permitido=None)
    print(f"  {nome}: {ok} conseguiram, {len(respostas) - ok} recusados ({', '.join(sorted({str(r.status) for r in respostas}))})")
    if ok != esperado_ok:
        reg.falha("corrida", "várias pessoas", nome, f"{ok} conseguiram ao mesmo tempo (o certo é {esperado_ok})")
    if erros:
        reg.falha("erro do servidor (500)", "várias pessoas", nome, f"{erros} erros do servidor na corrida")


def corridas():
    print("Corridas")
    locs = [sessao("locadora") for _ in range(20)]
    cs = locs[0].req("GET", "/api/cacambas").corpo
    livres = [x for x in cs if x["situacao"] == "disponivel"]
    # a corrida precisa de caçambas livres: a locadora cadastra o que faltar
    n = 1
    while len(livres) < 24:
        r = locs[0].req("POST", "/api/cacambas", {"codigo": f"CG{random.randint(100, 999)}{n}", "capacidade_m3": 4})
        n += 1
        if r.ok:
            livres.append(r.corpo)
    joao = next(m for m in locs[0].req("GET", "/api/motoristas").corpo)
    # 1) mesma caçamba em 20 pedidos
    pedidos = preparar_pedidos(20)
    cac = livres[0]["id"]
    rs = ao_mesmo_tempo([lambda p=p, c=c: c.req("POST", f"/api/ordens/{p}/aceitar", {"cacamba_id": cac, "motorista_id": joao["id"]})
                         for p, c in zip(pedidos, locs)])
    corrida("mesma caçamba em 20 pedidos", rs)
    # 2) mesmo pedido aceito por 10 pessoas, cada uma com uma caçamba
    pedido = preparar_pedidos(1)[0]
    rs = ao_mesmo_tempo([lambda c=c, k=k: c.req("POST", f"/api/ordens/{pedido}/aceitar", {"cacamba_id": k["id"], "motorista_id": joao["id"]})
                         for c, k in zip(locs[:10], livres[1:11])])
    corrida("mesmo pedido aceito por 10 pessoas", rs)
    # 3) mesmo CTR em 10 viagens: leva 10 pedidos até a retirada sem CTR
    mj = sessao("joao")
    emp = {e["nome"]: e for e in locs[0].req("GET", "/api/empresas?tipo=destinador").corpo}
    att = next(e for e in emp.values() if e.get("categoria") == "att")
    viagens = []
    for p in preparar_pedidos(10):
        livre = next((x for x in locs[0].req("GET", "/api/cacambas").corpo if x["situacao"] == "disponivel"), None)
        if not livre:
            break
        if not locs[0].req("POST", f"/api/ordens/{p}/aceitar", {"cacamba_id": livre["id"], "motorista_id": joao["id"]}).ok:
            continue
        mj.req("POST", f"/api/ordens/{p}/instalar", {})
        r = mj.req("POST", f"/api/ordens/{p}/retirar", {"volume_m3": 4, "classe": "A", "destinador_id": att["id"], "ctr_numero": ""})
        if r.ok:
            viagens.append(p)
    numero = f"{random.randint(100000000, 999999999)}"
    rs = ao_mesmo_tempo([lambda p=p, c=c: c.req("POST", f"/api/ordens/{p}/ctr", {"numero": numero}) for p, c in zip(viagens, locs)])
    corrida(f"mesmo CTR em {len(viagens)} viagens", rs)


def carga(usuarios, segundos):
    print(f"Carga: {usuarios} usuários por {segundos} s")
    perfis = ["alfa", "beta", "locadora", "att", "usina", "joao", "marcos", "paulo"]
    tempos, status = [], {}
    fim = time.time() + segundos

    def usuario(i):
        c = sessao(perfis[i % len(perfis)])
        leitura = {"construtora": ["/api/painel/construtora", "/api/ordens", "/api/obras"],
                   "transportadora": ["/api/painel/locadora", "/api/ordens", "/api/cacambas"],
                   "destinador": ["/api/painel/destino", "/api/ordens"]}[c.tipo]
        if c.papel == "motorista":
            leitura = ["/api/ordens", "/api/auth/eu"]
        r0 = random.Random(i)
        while time.time() < fim:
            caminho = r0.choice(leitura)
            if c.tipo == "construtora" and r0.random() < 0.1:
                obra = c.req("GET", "/api/obras").corpo[0]
                emp = {e["tipo"]: e["id"] for e in c.req("GET", "/api/empresas").corpo}
                r = c.req("POST", "/api/ordens", {"obra_id": obra["id"], "transportadora_id": emp["transportadora"],
                                                  "classe": "A", "capacidade_m3": 4})
            else:
                r = c.req("GET", caminho)
            with trava:
                tempos.append(r.ms)
                status[r.status] = status.get(r.status, 0) + 1
            reg.resposta(c.apelido, f"carga {caminho}", r, permitido=None)

    ts = [threading.Thread(target=usuario, args=(i,)) for i in range(usuarios)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    tempos.sort()
    p95 = tempos[int(len(tempos) * 0.95) - 1] if tempos else 0
    resumo = {"usuarios": usuarios, "segundos": segundos, "requisicoes": len(tempos),
              "por_segundo": round(len(tempos) / segundos, 1), "mediana_ms": round(statistics.median(tempos)) if tempos else 0,
              "p95_ms": round(p95), "pior_ms": round(tempos[-1]) if tempos else 0, "status": status}
    print("  ", resumo)
    if p95 > 2000:
        reg.falha("lento", "carga", "tempo de resposta", f"5% das respostas passaram de {round(p95)} ms")
    return resumo


if __name__ == "__main__":
    u = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    s = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    corridas()
    resumo = carga(u, s)
    reg.salvar({"carga": resumo})
    print(f"{len(reg.falhas)} falhas")
    for f in reg.falhas:
        print(" -", f["tipo"], "|", f["acao"], "|", f["detalhe"][:140])
