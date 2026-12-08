"""Login e logout."""
from datetime import timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..dominio.seguranca import LimiteTentativas, hash_token, novo_token, verificar_senha
from ..models import Sessao, Usuario, agora
from .deps import usuario_atual

router = APIRouter(prefix="/api/auth", tags=["login"])
_limite = LimiteTentativas(maximo=5, janela_s=15 * 60)        # por e-mail
_limite_ip = LimiteTentativas(maximo=30, janela_s=15 * 60)    # por computador: tentar vários e-mails


class Credenciais(BaseModel):
    email: str
    senha: str


def usuario_out(u: Usuario) -> dict:
    e = u.empresa
    return {"id": u.id, "nome": u.nome, "email": u.email, "papel": u.papel, "motorista_id": u.motorista_id,
            "empresa": {"id": e.id, "nome": e.nome, "tipo": e.tipo, "categoria": e.categoria, "municipio": e.municipio}}


@router.post("/login")
def login(dados: Credenciais, request: Request, db: Session = Depends(get_db)):
    email = dados.email.strip().lower()
    ip = request.client.host if request.client else "?"
    if _limite.bloqueado(email) or _limite_ip.bloqueado(ip):
        raise HTTPException(429, "Muitas tentativas. Espere 15 minutos e tente de novo.")
    u = db.scalar(select(Usuario).where(Usuario.email == email))
    # Mesma mensagem para e-mail inexistente e senha errada: não revela quem tem conta.
    if not u or not u.ativo or not verificar_senha(dados.senha, u.senha_hash):
        _limite.falhou(email)
        _limite_ip.falhou(ip)
        raise HTTPException(401, "E-mail ou senha incorretos.")
    _limite.acertou(email)
    token = novo_token()
    db.add(Sessao(token_hash=hash_token(token), usuario_id=u.id, expira_em=agora() + timedelta(hours=config.SESSAO_HORAS)))
    db.commit()
    return {"token": token, "usuario": usuario_out(u)}


@router.get("/eu")
def eu(u: Usuario = Depends(usuario_atual)):
    return usuario_out(u)


@router.post("/sair")
def sair(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    if authorization and authorization.lower().startswith("bearer "):
        s = db.scalar(select(Sessao).where(Sessao.token_hash == hash_token(authorization[7:].strip())))
        if s:
            db.delete(s)
            db.commit()
    return {"ok": True}


@router.get("/contas-teste")
def contas_teste(db: Session = Depends(get_db)):
    """Só existe com os dados de exemplo ligados. Facilita testar no computador."""
    if not config.CARREGAR_EXEMPLOS:
        raise HTTPException(404, "Não disponível.")
    us = db.scalars(select(Usuario).order_by(Usuario.empresa_id, Usuario.id))
    return {"senha": config.SENHA_TESTE,
            "contas": [{"email": u.email, "nome": u.nome, "papel": u.papel, "empresa": u.empresa.nome,
                        "tipo": u.empresa.tipo} for u in us]}
