"""Testes dos cadastros: obras, caçambas, motoristas, usuários e troca de senha."""
import os
import tempfile

import pytest

pytest.importorskip("fastapi")

_tmp = tempfile.mkdtemp()
os.environ.setdefault("DATABASE_URL", "sqlite:///" + os.path.join(_tmp, "teste.db"))
os.environ.setdefault("UPLOAD_DIR", os.path.join(_tmp, "uploads"))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

SENHA = "rcc12345"


@pytest.fixture(scope="module")
def cli():
    with TestClient(app) as c:
        yield c


def entrar(cli, email, senha=SENHA):
    r = cli.post("/api/auth/login", json={"email": email, "senha": senha})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_construtora_cadastra_obra(cli):
    alfa = entrar(cli, "alfa@exemplo.com")
    r = cli.post("/api/obras", headers=alfa, json={"nome": "  Galpão   Medeiros ", "endereco": "Av. Teste, 10",
                                                   "bairro": "Medeiros", "grande_gerador": True})
    assert r.status_code == 201 and r.json()["nome"] == "Galpão Medeiros" and r.json()["municipio"] == "Jundiaí"
    oid = r.json()["id"]
    assert cli.put(f"/api/obras/{oid}", headers=alfa, json={"nome": "Galpão Medeiros II", "endereco": "Av. Teste, 10",
                                                            "bairro": "Medeiros"}).json()["grande_gerador"] is False
    # outra construtora não edita, locadora não cadastra obra
    assert cli.put(f"/api/obras/{oid}", headers=entrar(cli, "beta@exemplo.com"),
                   json={"nome": "X obra", "endereco": "Rua 1, 1", "bairro": "Centro"}).status_code == 404
    assert cli.post("/api/obras", headers=entrar(cli, "locadora@exemplo.com"),
                    json={"nome": "Obra", "endereco": "Rua 1, 1", "bairro": "Centro"}).status_code == 403
    assert cli.post("/api/obras", headers=alfa, json={"nome": "A", "endereco": "x", "bairro": "y"}).status_code == 422


def test_locadora_cadastra_cacamba(cli):
    loc = entrar(cli, "locadora@exemplo.com")
    r = cli.post("/api/cacambas", headers=loc, json={"codigo": " c20 ", "capacidade_m3": 5})
    assert r.status_code == 201 and r.json()["codigo"] == "C20" and r.json()["situacao"] == "disponivel"
    assert cli.post("/api/cacambas", headers=loc, json={"codigo": "C20", "capacidade_m3": 4}).status_code == 400
    assert cli.post("/api/cacambas", headers=loc, json={"codigo": "C/21", "capacidade_m3": 4}).status_code == 400
    assert cli.post("/api/cacambas", headers=loc, json={"codigo": "C21", "capacidade_m3": 90}).status_code == 422
    cid = r.json()["id"]
    assert cli.post(f"/api/cacambas/{cid}/ativa", headers=loc).json()["situacao"] == "inativa"
    assert cli.post(f"/api/cacambas/{cid}/ativa", headers=loc).json()["situacao"] == "disponivel"
    em_uso = next(c for c in cli.get("/api/cacambas", headers=loc).json() if c["ordem_id"])
    assert cli.post(f"/api/cacambas/{em_uso['id']}/ativa", headers=loc).status_code == 400


def test_locadora_cadastra_motorista_e_login_dele(cli):
    loc = entrar(cli, "locadora@exemplo.com")
    assert cli.post("/api/motoristas", headers=loc, json={"nome": "Rita Alves", "placa": "AB12345"}).status_code == 400
    m = cli.post("/api/motoristas", headers=loc, json={"nome": "Rita Alves", "placa": "bra2e19"}).json()
    assert m["placa"] == "BRA2E19" and m["tem_login"] is False
    r = cli.post("/api/usuarios", headers=loc, json={"nome": "Rita Alves", "email": "rita@exemplo.com",
                                                      "papel": "motorista", "senha": "fraca", "motorista_id": m["id"]})
    assert r.status_code == 400 and "8 caracteres" in r.json()["detail"]
    r = cli.post("/api/usuarios", headers=loc, json={"nome": "Rita Alves", "email": "rita@exemplo.com",
                                                      "papel": "motorista", "senha": "rita2026ok", "motorista_id": m["id"]})
    assert r.status_code == 201, r.text
    rita = entrar(cli, "rita@exemplo.com", "rita2026ok")
    assert cli.get("/api/ordens", headers=rita).json() == []
    # desativar o motorista desativa o login
    assert cli.post(f"/api/motoristas/{m['id']}/ativo", headers=loc).json()["ativo"] is False
    assert cli.post("/api/auth/login", json={"email": "rita@exemplo.com", "senha": "rita2026ok"}).status_code == 401
    assert all(x["nome"] != "Rita Alves" for x in cli.get("/api/motoristas", headers=loc).json())


def test_usuarios_so_o_admin(cli):
    alfa = entrar(cli, "alfa@exemplo.com")
    r = cli.post("/api/usuarios", headers=alfa, json={"nome": "Otávio Op", "email": "op@alfa.com", "papel": "operador", "senha": "operador123"})
    assert r.status_code == 201
    assert cli.post("/api/usuarios", headers=alfa, json={"nome": "Outro", "email": "OP@alfa.com", "papel": "operador", "senha": "operador123"}).status_code == 400
    op = entrar(cli, "op@alfa.com", "operador123")
    assert cli.get("/api/usuarios", headers=op).status_code == 403
    assert cli.post("/api/obras", headers=op, json={"nome": "Obra do operador", "endereco": "Rua 2, 20", "bairro": "Centro"}).status_code == 201
    meu_id = next(x["id"] for x in cli.get("/api/usuarios", headers=alfa).json() if x["email"] == "alfa@exemplo.com")
    assert cli.patch(f"/api/usuarios/{meu_id}", headers=alfa, json={"ativo": False}).status_code == 400
    # desativar derruba o login aberto
    assert cli.patch(f"/api/usuarios/{r.json()['id']}", headers=alfa, json={"ativo": False}).json()["ativo"] is False
    assert cli.get("/api/auth/eu", headers=op).status_code == 401
    # admin de outra empresa não mexe
    assert cli.patch(f"/api/usuarios/{r.json()['id']}", headers=entrar(cli, "beta@exemplo.com"), json={"ativo": True}).status_code == 404


def test_trocar_minha_senha(cli):
    att = entrar(cli, "att@exemplo.com")
    assert cli.post("/api/auth/senha", headers=att, json={"atual": "errada", "nova": "novaSenha1"}).status_code == 400
    assert cli.post("/api/auth/senha", headers=att, json={"atual": SENHA, "nova": "curta"}).status_code == 400
    assert cli.post("/api/auth/senha", headers=att, json={"atual": SENHA, "nova": "novaSenha1"}).json()["ok"]
    entrar(cli, "att@exemplo.com", "novaSenha1")
    cli.post("/api/auth/senha", headers=att, json={"atual": "novaSenha1", "nova": SENHA})


def test_simulacao_so_admin(cli):
    r = cli.get("/api/simulacao", headers=entrar(cli, "locadora@exemplo.com"))
    assert r.status_code == 200 and "mirofish_url" in r.json()
    assert cli.get("/api/simulacao", headers=entrar(cli, "joao@exemplo.com")).status_code == 403


def test_erro_de_formulario_em_portugues(cli):
    alfa = entrar(cli, "alfa@exemplo.com")
    r = cli.post("/api/obras", headers=alfa, json={"nome": "A", "endereco": "Rua X, 1"})
    assert r.status_code == 422
    msg = r.json()["detail"]
    assert isinstance(msg, str) and "Nome" in msg and "Falta preencher: bairro." in msg
    r = cli.post("/api/ordens", headers=alfa, json={"obra_id": "abc", "transportadora_id": 1, "classe": "A", "capacidade_m3": 4})
    assert r.json()["detail"] == "Obra: precisa ser um número."


def test_ctr_nao_muda_em_silencio(cli):
    loc = entrar(cli, "locadora@exemplo.com")
    o = next(x for x in cli.get("/api/ordens", headers=loc).json() if x["status"] in ("retirada", "recebida") and x["ctr_numero"])
    r = cli.post(f"/api/ordens/{o['id']}/ctr", headers=loc, json={"numero": "2026/111111"})
    assert r.status_code == 400 and "correção" in r.json()["detail"]
    r = cli.post(f"/api/ordens/{o['id']}/ctr", headers=loc, json={"numero": "2026/111111", "corrigir": True})
    assert r.status_code == 400 and "motivo" in r.json()["detail"]  # correção sem explicar não passa
    r = cli.post(f"/api/ordens/{o['id']}/ctr", headers=loc, json={"numero": "2026/111111", "corrigir": True,
                                                                 "motivo": "Digitei o número errado na retirada"})
    assert r.status_code == 200 and r.json()["eventos"][-1]["tipo"] == "ctr_corrigido"
    assert "Digitei o número errado" in r.json()["eventos"][-1]["detalhe"]
    assert o["ctr_numero"] in r.json()["eventos"][-1]["detalhe"]


def test_mtr_checa_permissao_antes(cli):
    att = entrar(cli, "att@exemplo.com")
    o = next(x for x in cli.get("/api/ordens", headers=att).json())
    assert cli.post(f"/api/ordens/{o['id']}/mtr", headers=att).status_code == 403


def test_app_instalavel_do_motorista(cli):
    m = cli.get("/manifest.webmanifest")
    assert m.status_code == 200 and m.json()["start_url"] == "/#app-motorista"
    for icone in m.json()["icons"]:
        r = cli.get(icone["src"])
        assert r.status_code == 200 and r.content[:4] == b"\x89PNG"
    sw = cli.get("/sw.js")
    assert sw.status_code == 200 and sw.headers["service-worker-allowed"] == "/"
    assert cli.get("/app/..%2Fmanifest.webmanifest").status_code == 404
    assert cli.get("/app/qualquer.png").status_code == 404
    assert cli.get("/api/rede").status_code == 401
    r = cli.get("/api/rede", headers=entrar(cli, "locadora@exemplo.com"))
    assert r.status_code == 200 and isinstance(r.json()["enderecos"], list)
