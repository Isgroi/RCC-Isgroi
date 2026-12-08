"""Segurança: cabeçalhos, sessões, força bruta e duas pessoas mexendo ao mesmo tempo."""
import base64
import hashlib
import os
import re
import tempfile

import pytest

pytest.importorskip("fastapi")
_tmp = tempfile.mkdtemp()
os.environ.setdefault("DATABASE_URL", "sqlite:///" + os.path.join(_tmp, "teste.db"))
os.environ.setdefault("UPLOAD_DIR", os.path.join(_tmp, "uploads"))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402
from sqlalchemy.exc import IntegrityError  # noqa: E402
from sqlalchemy.orm.exc import StaleDataError  # noqa: E402

from app import config  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Ordem  # noqa: E402

SENHA = "rcc12345"


@pytest.fixture(scope="module")
def cli():
    with TestClient(app) as c:
        yield c


def entrar(cli, email, senha=SENHA):
    r = cli.post("/api/auth/login", json={"email": email, "senha": senha})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_cabecalhos_de_seguranca(cli):
    r = cli.get("/")
    csp = r.headers["content-security-policy"]
    assert "frame-ancestors 'none'" in csp and "object-src 'none'" in csp and "'unsafe-inline'" not in csp.split("style-src")[0]
    # o hash na política é o do script que está de fato na página
    html = (config.FRONTEND_DIR / "index.html").read_text(encoding="utf-8")
    for s in re.findall(r"<script>(.*?)</script>", html, re.S):
        assert base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode() in csp
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["x-frame-options"] == "DENY"
    assert cli.get("/api/padroes").headers["cache-control"] == "no-store"


def test_trocar_senha_derruba_as_outras_sessoes(cli):
    celular, pc = entrar(cli, "paulo@exemplo.com"), entrar(cli, "paulo@exemplo.com")
    r = cli.post("/api/auth/senha", headers=pc, json={"atual": SENHA, "nova": "novaSenha2026"})
    assert r.status_code == 200
    assert cli.get("/api/auth/eu", headers=pc).status_code == 200        # quem trocou continua
    assert cli.get("/api/auth/eu", headers=celular).status_code == 401   # o outro aparelho cai
    assert cli.post("/api/auth/senha", headers=pc, json={"atual": "novaSenha2026", "nova": SENHA}).status_code == 200


def test_mesma_cacamba_nao_entra_em_duas_ordens_ativas(cli):
    with SessionLocal() as db:
        ativa = db.scalars(select(Ordem).where(Ordem.status == "instalada")).first()
        livre = db.scalars(select(Ordem).where(Ordem.status == "solicitado")).first()
        assert ativa and livre and ativa.cacamba_em_uso == ativa.cacamba_id
        livre.cacamba_id, livre.status = ativa.cacamba_id, "aceito"   # burlando a regra direto no banco
        with pytest.raises(IntegrityError):
            db.commit()


def test_duas_pessoas_na_mesma_ordem(cli):
    with SessionLocal() as a, SessionLocal() as b:
        oid = a.scalars(select(Ordem).where(Ordem.status == "instalada")).first().id
        oa, ob = a.get(Ordem, oid), b.get(Ordem, oid)
        oa.divergencia = "primeira pessoa"
        a.commit()
        ob.divergencia = "segunda pessoa, com a tela desatualizada"
        with pytest.raises(StaleDataError):
            b.commit()


def test_forca_bruta_trocando_de_email(cli):
    from app.api import auth
    try:
        for i in range(30):
            cli.post("/api/auth/login", json={"email": f"chute{i}@exemplo.com", "senha": "123"})
        r = cli.post("/api/auth/login", json={"email": "alfa@exemplo.com", "senha": SENHA})
        assert r.status_code == 429   # o computador que tentou 30 e-mails fica bloqueado um tempo
    finally:
        auth._limite_ip._falhas.clear()
