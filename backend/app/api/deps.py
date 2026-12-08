"""Quem está usando o sistema: lê o token do login e devolve o usuário e a empresa dele."""
from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dominio.seguranca import hash_token
from ..models import Empresa, Ordem, Sessao, Usuario, agora


def usuario_atual(authorization: str | None = Header(default=None), db: Session = Depends(get_db)) -> Usuario:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Faça login para continuar.")
    sessao = db.scalar(select(Sessao).where(Sessao.token_hash == hash_token(authorization[7:].strip())))
    if not sessao or sessao.expira_em < agora():
        raise HTTPException(401, "Sua sessão expirou. Entre de novo.")
    if not sessao.usuario.ativo:
        raise HTTPException(401, "Usuário desativado.")
    return sessao.usuario


def empresa_atual(u: Usuario = Depends(usuario_atual)) -> Empresa:
    return u.empresa


def participa(ordem: Ordem, u: Usuario) -> bool:
    """A empresa só vê a ordem se fizer parte dela. O motorista só vê as viagens dele."""
    if u.papel == "motorista":
        return ordem.motorista_id is not None and ordem.motorista_id == u.motorista_id
    return u.empresa_id in {ordem.obra.construtora_id, ordem.transportadora_id, ordem.destinador_id}


def exigir_gestor(u: Usuario) -> None:
    if u.papel == "motorista":
        raise HTTPException(403, "O motorista só registra instalação e retirada das viagens dele.")
