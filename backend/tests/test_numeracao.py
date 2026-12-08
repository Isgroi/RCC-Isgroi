"""Ninguém burla a numeração pelo sistema: CTR e MTR únicos, CDF só junta viagens compatíveis,
correção exige motivo e o histórico tem lacre que denuncia alteração direta no banco."""
import os
import tempfile

import pytest

pytest.importorskip("fastapi")
_tmp = tempfile.mkdtemp()
os.environ.setdefault("DATABASE_URL", "sqlite:///" + os.path.join(_tmp, "teste.db"))
os.environ.setdefault("UPLOAD_DIR", os.path.join(_tmp, "uploads"))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.seed import ATT, CONSTRUTORA_1, LOCADORA, MOTORISTA_JOAO, OBRA_PRINCIPAL  # noqa: E402,F401

SENHA = "rcc12345"
_tok: dict = {}


@pytest.fixture(scope="module")
def cli():
    with TestClient(app) as c:
        yield c


def h(cli, email):
    if email not in _tok:
        r = cli.post("/api/auth/login", json={"email": email, "senha": SENHA})
        assert r.status_code == 200, r.text
        _tok[email] = {"Authorization": "Bearer " + r.json()["token"]}
    return _tok[email]


def viagem(cli, construtora, destino=ATT, ctr="", mtr=False):
    """Leva uma caçamba do pedido até a retirada (ou recebimento) e devolve o id da ordem."""
    c, loc, mj = h(cli, construtora), h(cli, "locadora@exemplo.com"), h(cli, "joao@exemplo.com")
    emp = {e["nome"]: e["id"] for e in cli.get("/api/empresas", headers=c).json()}
    obra = cli.get("/api/obras", headers=c).json()[0]
    oid = cli.post("/api/ordens", headers=c, json={"obra_id": obra["id"], "transportadora_id": emp[LOCADORA],
                                                   "classe": "A", "capacidade_m3": 4}).json()["id"]
    livre = next(x for x in cli.get("/api/cacambas", headers=loc).json() if x["situacao"] == "disponivel")
    joao = next(m for m in cli.get("/api/motoristas", headers=loc).json() if m["nome"] == MOTORISTA_JOAO)
    assert cli.post(f"/api/ordens/{oid}/aceitar", headers=loc, json={"cacamba_id": livre["id"], "motorista_id": joao["id"]}).status_code == 200
    assert cli.post(f"/api/ordens/{oid}/instalar", headers=mj, json={}).status_code == 200
    if mtr:
        assert cli.post(f"/api/ordens/{oid}/mtr", headers=c).status_code == 200
    r = cli.post(f"/api/ordens/{oid}/retirar", headers=mj, json={"volume_m3": 4, "classe": "A",
                                                                 "destinador_id": emp[destino], "ctr_numero": ctr})
    return oid, r


def test_ctr_nao_vale_para_duas_viagens(cli):
    a, r = viagem(cli, "alfa@exemplo.com", ctr="2026/700001")
    assert r.status_code == 200
    # mesmo CTR na retirada de outra viagem: recusado
    b, r = viagem(cli, "alfa@exemplo.com", ctr="2026/700001")
    assert r.status_code == 409 and "outra viagem" in r.json()["detail"]
    # a viagem b continua instalada; a locadora tenta anexar depois o mesmo CTR: recusado também
    mj = h(cli, "joao@exemplo.com")
    emp = {e["nome"]: e["id"] for e in cli.get("/api/empresas", headers=mj).json()}
    assert cli.post(f"/api/ordens/{b}/retirar", headers=mj, json={"volume_m3": 4, "classe": "A",
                    "destinador_id": emp[ATT], "ctr_numero": ""}).status_code == 200
    loc = h(cli, "locadora@exemplo.com")
    r = cli.post(f"/api/ordens/{b}/ctr", headers=loc, json={"numero": " 2026/700001 "})
    assert r.status_code == 409
    assert cli.post(f"/api/ordens/{b}/ctr", headers=loc, json={"numero": "2026/700002"}).status_code == 200
    # nem na correção dá para pegar o CTR de outra viagem
    r = cli.post(f"/api/ordens/{b}/ctr", headers=loc, json={"numero": "2026/700001", "corrigir": True,
                                                           "motivo": "Tentando pegar o número da outra"})
    assert r.status_code == 409


def test_cdf_so_junta_viagens_compativeis(cli):
    att = h(cli, "att@exemplo.com")
    a, r = viagem(cli, "alfa@exemplo.com", ctr="2026/700010", mtr=True)
    b, _ = viagem(cli, "alfa@exemplo.com", ctr="2026/700011", mtr=True)
    c, _ = viagem(cli, "beta@exemplo.com", ctr="2026/700012", mtr=True)
    for oid in (a, b, c):
        assert cli.post(f"/api/ordens/{oid}/receber", headers=att, json={"massa_kg": 4000}).status_code == 200
    assert cli.post(f"/api/ordens/{a}/cdf", headers=att, json={"numero": "880001"}).status_code == 200
    # mesma construtora, mesmo destino: um CDF pode cobrir as duas viagens
    assert cli.post(f"/api/ordens/{b}/cdf", headers=att, json={"numero": "880001"}).status_code == 200
    # outra construtora: não pode usar o CDF da Alfa
    r = cli.post(f"/api/ordens/{c}/cdf", headers=att, json={"numero": "0880001"})
    assert r.status_code == 409 and "outro gerador" in r.json()["detail"]


def test_historico_tem_lacre_e_denuncia_alteracao_no_banco(cli):
    oid, _ = viagem(cli, "alfa@exemplo.com", ctr="2026/700020")
    alfa = h(cli, "alfa@exemplo.com")
    r = cli.get(f"/api/ordens/{oid}", headers=alfa).json()
    assert r["historico"]["integro"] is True
    # alguém mexe direto no banco e troca o CTR registrado no histórico
    from sqlalchemy import select
    from app.database import SessionLocal
    from app.models import Evento
    with SessionLocal() as db:
        ev = db.scalars(select(Evento).where(Evento.ordem_id == oid, Evento.tipo == "retirada")).one()
        ev.detalhe = ev.detalhe.replace("ATT", "Aterro clandestino")
        db.commit()
    r = cli.get(f"/api/ordens/{oid}/historico", headers=alfa).json()
    assert r["integro"] is False and "alterado" in r["mensagem"]


def test_valores_que_o_postgresql_nao_guarda_viram_aviso(cli):
    alfa = h(cli, "alfa@exemplo.com")
    r = cli.post("/api/ordens", headers=alfa, json={"obra_id": 999999999999, "transportadora_id": 3, "classe": "C", "capacidade_m3": 4})
    assert r.status_code == 422 and "obra" in r.json()["detail"].lower()
    assert cli.get("/api/ordens/999999999999", headers=alfa).status_code in (400, 404)
    loc = h(cli, "locadora@exemplo.com")
    o = cli.get("/api/ordens", headers=loc).json()[0]
    r = cli.post(f"/api/ordens/{o['id']}/instalar", headers=loc, json={"observacao": "\u0000"})
    assert r.status_code == 422 and "caractere" in r.json()["detail"]


def test_painel_da_construtora_so_mostra_o_que_e_dela(cli):
    alfa, beta = h(cli, "alfa@exemplo.com"), h(cli, "beta@exemplo.com")
    ra = cli.get("/api/painel/construtora", headers=alfa).json()
    rb = cli.get("/api/painel/construtora?dias=30", headers=beta).json()
    assert ra["construtora"] == CONSTRUTORA_1 and ra["totais"]["viagens"] > 10   # histórico de exemplo
    nomes_a = {o["nome"] for o in ra["por_obra"]}
    nomes_b = {o["nome"] for o in rb["por_obra"]}
    assert OBRA_PRINCIPAL in nomes_a and not nomes_a & nomes_b
    assert rb["periodo_dias"] == 30 and len(rb["semanas"]) == 10
    assert cli.get("/api/painel/construtora", headers=h(cli, "locadora@exemplo.com")).status_code == 403
    assert cli.get("/api/painel/construtora?dias=0", headers=alfa).status_code == 422


def test_paineis_da_locadora_e_do_destino(cli):
    loc, att = h(cli, "locadora@exemplo.com"), h(cli, "att@exemplo.com")
    rl = cli.get("/api/painel/locadora?dias=30", headers=loc).json()
    assert rl["empresa"] == LOCADORA and rl["totais"]["frota"] >= 12 and rl["totais"]["viagens"] > 0
    assert 0 <= rl["totais"]["ocupacao_pct"] <= 100 and rl["por_motorista"]
    rd = cli.get("/api/painel/destino", headers=att).json()
    assert rd["empresa"] == ATT and rd["totais"]["cargas"] > 0 and rd["totais"]["toneladas"] > 0
    # cada um só vê o próprio painel; motorista não vê o da locadora
    assert cli.get("/api/painel/locadora", headers=att).status_code == 403
    assert cli.get("/api/painel/destino", headers=loc).status_code == 403
    assert cli.get("/api/painel/locadora", headers=h(cli, "joao@exemplo.com")).status_code == 403
