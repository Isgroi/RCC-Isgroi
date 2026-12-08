"""Testes da API inteira (servidor + banco SQLite temporário).

Precisam das dependências: `pip install -r requirements.txt` e depois `pytest`.
"""
import os
import tempfile

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(_tmp, "teste.db")
os.environ["UPLOAD_DIR"] = os.path.join(_tmp, "uploads")
os.environ["MTR_MODO"] = "simulacao"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.seed import ATT, CONSTRUTORA_1, LOCADORA, MOTORISTA_JOAO, OBRA_PRINCIPAL  # noqa: E402,F401

SENHA = "rcc12345"
PDF = b"%PDF-1.4\n% teste\n"
JPG = b"\xff\xd8\xff\xe0" + b"0" * 64


@pytest.fixture(scope="module")
def cli():
    with TestClient(app) as c:
        yield c


_cache = {}


def h(cli, email):
    if email not in _cache:
        r = cli.post("/api/auth/login", json={"email": email, "senha": SENHA})
        assert r.status_code == 200, r.text
        _cache[email] = {"Authorization": "Bearer " + r.json()["token"]}
    return _cache[email]


def _ids(cli):
    return {e["nome"]: e["id"] for e in cli.get("/api/empresas", headers=h(cli, "alfa@exemplo.com")).json()}


def test_saude(cli):
    assert cli.get("/api/saude").json()["ok"] is True


def test_login(cli):
    assert cli.get("/api/ordens").status_code == 401
    assert cli.post("/api/auth/login", json={"email": "alfa@exemplo.com", "senha": "errada"}).status_code == 401
    r = cli.post("/api/auth/login", json={"email": "ALFA@exemplo.com ", "senha": SENHA}).json()
    assert r["usuario"]["empresa"]["tipo"] == "construtora" and "senha" not in str(r["usuario"])
    hd = {"Authorization": "Bearer " + r["token"]}
    assert cli.get("/api/auth/eu", headers=hd).json()["email"] == "alfa@exemplo.com"
    cli.post("/api/auth/sair", headers=hd)
    assert cli.get("/api/auth/eu", headers=hd).status_code == 401  # token não vale mais


def test_bloqueio_por_tentativas(cli):
    for _ in range(5):
        cli.post("/api/auth/login", json={"email": "usina@exemplo.com", "senha": "x"})
    assert cli.post("/api/auth/login", json={"email": "usina@exemplo.com", "senha": SENHA}).status_code == 429


def test_ciclo_completo_com_arquivos(cli):
    e = _ids(cli)
    alfa, loc, att = h(cli, "alfa@exemplo.com"), h(cli, "locadora@exemplo.com"), h(cli, "att@exemplo.com")
    obra = cli.get("/api/obras", headers=alfa).json()[0]
    r = cli.post("/api/ordens", headers=alfa, json={"obra_id": obra["id"], "transportadora_id": e[LOCADORA],
                                                    "classe": "A", "capacidade_m3": 4})
    assert r.status_code == 201, r.text
    oid = r.json()["id"]

    livre = next(c for c in cli.get("/api/cacambas", headers=loc).json() if c["situacao"] == "disponivel")
    joao = next(m for m in cli.get("/api/motoristas", headers=loc).json() if m["nome"] == MOTORISTA_JOAO)
    assert cli.post(f"/api/ordens/{oid}/aceitar", headers=loc, json={"cacamba_id": livre["id"], "motorista_id": joao["id"]}).status_code == 200

    # o motorista João vê a viagem dele, instala e manda a foto
    mj = h(cli, "joao@exemplo.com")
    assert any(o["id"] == oid for o in cli.get("/api/ordens", headers=mj).json())
    assert cli.post(f"/api/ordens/{oid}/instalar", headers=mj, json={"observacao": "portão"}).json()["status"] == "instalada"
    r = cli.post(f"/api/ordens/{oid}/arquivos", headers=mj, data={"tipo": "foto_instalacao"},
                 files={"arquivo": ("c.jpg", JPG, "image/jpeg")})
    assert r.status_code == 201, r.text
    # foto falsa (PDF renomeado) é recusada
    assert cli.post(f"/api/ordens/{oid}/arquivos", headers=mj, data={"tipo": "foto_instalacao"},
                    files={"arquivo": ("c.jpg", PDF, "image/jpeg")}).status_code == 400
    # motorista não gera MTR nem cancela
    assert cli.post(f"/api/ordens/{oid}/cancelar", headers=mj).status_code == 403

    # CTR com formato errado é recusado, com o formato certo passa
    bad = cli.post(f"/api/ordens/{oid}/retirar", headers=mj, json={"volume_m3": 4, "classe": "A", "destinador_id": e[ATT], "ctr_numero": "abc"})
    assert bad.status_code == 400 and "001245890" in bad.json()["detail"]
    r = cli.post(f"/api/ordens/{oid}/retirar", headers=mj, json={"volume_m3": 4, "classe": "A", "destinador_id": e[ATT], "ctr_numero": "2026/000999"})
    assert r.json()["status"] == "retirada", r.text
    assert cli.post(f"/api/ordens/{oid}/arquivos", headers=loc, data={"tipo": "ctr"}, files={"arquivo": ("ctr.pdf", PDF, "application/pdf")}).status_code == 201

    assert cli.post(f"/api/ordens/{oid}/receber", headers=att, json={"massa_kg": 99999999}).status_code == 400
    r = cli.post(f"/api/ordens/{oid}/receber", headers=att, json={"massa_kg": 5100})
    assert r.json()["status"] == "recebida" and r.json()["comprovada"] is True
    # obra comum, sem MTR: não existe CDF para registrar
    r = cli.post(f"/api/ordens/{oid}/cdf", headers=att, json={"numero": "123456"})
    assert r.status_code == 400 and "não precisa de CDF" in r.json()["detail"]

    arqs = cli.get(f"/api/ordens/{oid}/arquivos", headers=alfa).json()
    assert {a["tipo"] for a in arqs} == {"foto_instalacao", "ctr"}
    baixado = cli.get(f"/api/arquivos/{arqs[0]['id']}", headers=alfa)
    assert baixado.status_code == 200 and baixado.content == JPG
    # outra construtora não baixa
    assert cli.get(f"/api/arquivos/{arqs[0]['id']}", headers=h(cli, "beta@exemplo.com")).status_code == 404


def test_motorista_so_ve_o_que_e_dele(cli):
    marcos = h(cli, "marcos@exemplo.com")
    ordens = cli.get("/api/ordens", headers=marcos).json()
    assert ordens and all(o["motorista"]["nome"] == "Marcos Aurélio Lima" for o in ordens)
    assert cli.get("/api/cacambas", headers=marcos).status_code == 403


def test_regras_de_quem_faz_o_que(cli):
    loc = h(cli, "locadora@exemplo.com")
    instalada = next(o for o in cli.get("/api/ordens", headers=loc).json() if o["status"] == "instalada")
    assert cli.post(f"/api/ordens/{instalada['id']}/mtr", headers=loc).status_code == 403
    assert cli.get("/api/cacambas", headers=h(cli, "att@exemplo.com")).status_code == 403


def test_uma_construtora_nao_ve_a_obra_da_outra(cli):
    alfa, beta = h(cli, "alfa@exemplo.com"), h(cli, "beta@exemplo.com")
    da_alfa = cli.get("/api/ordens", headers=alfa).json()
    assert da_alfa and all(o["construtora"] == CONSTRUTORA_1 for o in da_alfa)
    assert cli.get(f"/api/ordens/{da_alfa[0]['id']}", headers=beta).status_code == 404


def test_mtr_e_documentos_da_grande_geradora(cli):
    beta = h(cli, "beta@exemplo.com")
    o = next(x for x in cli.get("/api/ordens", headers=beta).json()
             if x["status"] == "instalada" and x["mtr_exigido"] and not x["mtr_numero"])
    docs = {d["sigla"]: d["situacao"] for d in cli.get(f"/api/ordens/{o['id']}/documentos", headers=beta).json()["documentos"]}
    assert docs["MTR"] == "exigido"
    r = cli.post(f"/api/ordens/{o['id']}/mtr", headers=beta).json()
    assert r["numero"].startswith("SIM-") and r["valido"] is False
    assert cli.get(f"/api/ordens/{o['id']}/mtr", headers=h(cli, "locadora@exemplo.com")).json()["numero"] == r["numero"]


def test_relatorio_e_cacambas(cli):
    alfa, loc = h(cli, "alfa@exemplo.com"), h(cli, "locadora@exemplo.com")
    obra = next(o for o in cli.get("/api/obras", headers=alfa).json() if o["nome"] == OBRA_PRINCIPAL)
    assert cli.get(f"/api/obras/{obra['id']}/relatorio", headers=alfa).json()["totais"]["massa_kg"] >= 5200
    assert cli.get(f"/api/obras/{obra['id']}/relatorio", headers=h(cli, "beta@exemplo.com")).status_code == 404
    cs = cli.get("/api/cacambas", headers=loc).json()
    em_uso = next(c for c in cs if c["ordem_id"])
    assert cli.post(f"/api/cacambas/{em_uso['id']}/manutencao", headers=loc).status_code == 400
    assert cli.get(f"/api/cacambas/{em_uso['id']}", headers=loc).json()["viagens"]


def test_destinos_tem_categoria(cli):
    ds = cli.get("/api/empresas?tipo=destinador", headers=h(cli, "locadora@exemplo.com")).json()
    assert {d["categoria"] for d in ds} == {"att", "usina", "aterro_inertes"}
    assert cli.get("/api/padroes").json()["placa"]["confirmado"] is True
