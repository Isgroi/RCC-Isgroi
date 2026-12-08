"""Cadastros: obras, caçambas, motoristas e usuários.

Quem pode:
- obras: construtora (administrador ou operador)
- caçambas e motoristas: locadora (administrador ou operador)
- usuários: só o administrador da própria empresa
"""
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dominio.ordens import ATIVOS, RegraViolada
from ..dominio.seguranca import hash_senha, hash_token, verificar_senha
from ..dominio.validacoes import validar_email, validar_placa, validar_senha_nova
from ..models import Cacamba, Motorista, Obra, Ordem, Sessao, Usuario
from ..schemas import CacambaDados, EdicaoUsuario, MotoristaDados, NovoUsuario, ObraDados, TrocaSenha
from .cadastros import cacamba_out
from .deps import exigir_gestor, usuario_atual

router = APIRouter(prefix="/api", tags=["cadastros"])

ATIVOS_V = [s.value for s in ATIVOS]


def _tipo(u: Usuario, tipo: str, o_que: str) -> None:
    exigir_gestor(u)
    if u.empresa.tipo != tipo:
        raise HTTPException(403, f"Só a {tipo} cadastra {o_que}.")


def _admin(u: Usuario) -> None:
    if u.papel != "admin":
        raise HTTPException(403, "Só o administrador da empresa gerencia usuários.")


def _limpo(t: str) -> str:
    return " ".join(t.split())


# ---------- obras ----------

def obra_out(o: Obra) -> dict:
    return {"id": o.id, "nome": o.nome, "endereco": o.endereco, "bairro": o.bairro,
            "municipio": o.municipio, "grande_gerador": o.grande_gerador}


@router.post("/obras", status_code=201)
def criar_obra(d: ObraDados, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    _tipo(u, "construtora", "obras")
    o = Obra(nome=_limpo(d.nome), endereco=_limpo(d.endereco), bairro=_limpo(d.bairro),
             municipio=_limpo(d.municipio), grande_gerador=d.grande_gerador, construtora_id=u.empresa_id)
    db.add(o)
    db.commit()
    return obra_out(o)


@router.put("/obras/{obra_id}")
def editar_obra(obra_id: int, d: ObraDados, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    _tipo(u, "construtora", "obras")
    o = db.get(Obra, obra_id)
    if not o or o.construtora_id != u.empresa_id:
        raise HTTPException(404, "Obra não encontrada.")
    o.nome, o.endereco, o.bairro, o.municipio = _limpo(d.nome), _limpo(d.endereco), _limpo(d.bairro), _limpo(d.municipio)
    o.grande_gerador = d.grande_gerador
    db.commit()
    return obra_out(o)


# ---------- caçambas ----------

def _codigo_cacamba(codigo: str) -> str:
    c = codigo.strip().upper().replace(" ", "")
    if not c.replace("-", "").isalnum():
        raise HTTPException(400, "O código da caçamba aceita só letras, números e hífen. Ex.: C09.")
    return c


def _codigo_livre(db: Session, u: Usuario, codigo: str, ignorar_id: int | None = None) -> None:
    q = select(Cacamba).where(Cacamba.transportadora_id == u.empresa_id, func.upper(Cacamba.codigo) == codigo)
    existe = db.scalar(q)
    if existe and existe.id != ignorar_id:
        raise HTTPException(400, f"Já existe a caçamba {codigo} na sua frota.")


@router.post("/cacambas", status_code=201)
def criar_cacamba(d: CacambaDados, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    _tipo(u, "transportadora", "caçambas")
    codigo = _codigo_cacamba(d.codigo)
    _codigo_livre(db, u, codigo)
    c = Cacamba(codigo=codigo, capacidade_m3=d.capacidade_m3, transportadora_id=u.empresa_id)
    db.add(c)
    db.commit()
    return cacamba_out(db, c)


@router.put("/cacambas/{cacamba_id}")
def editar_cacamba(cacamba_id: int, d: CacambaDados, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    _tipo(u, "transportadora", "caçambas")
    c = db.get(Cacamba, cacamba_id)
    if not c or c.transportadora_id != u.empresa_id:
        raise HTTPException(404, "Caçamba não encontrada.")
    codigo = _codigo_cacamba(d.codigo)
    _codigo_livre(db, u, codigo, ignorar_id=c.id)
    c.codigo, c.capacidade_m3 = codigo, d.capacidade_m3
    db.commit()
    return cacamba_out(db, c)


@router.post("/cacambas/{cacamba_id}/ativa")
def alternar_cacamba_ativa(cacamba_id: int, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    """Tira a caçamba da frota (ou devolve). O histórico dela continua guardado."""
    _tipo(u, "transportadora", "caçambas")
    c = db.get(Cacamba, cacamba_id)
    if not c or c.transportadora_id != u.empresa_id:
        raise HTTPException(404, "Caçamba não encontrada.")
    if c.ativa and db.scalar(select(Ordem).where(Ordem.cacamba_id == c.id, Ordem.status.in_(ATIVOS_V))):
        raise HTTPException(400, f"A caçamba {c.codigo} está em uso. Ela só sai da frota quando voltar ao pátio.")
    c.ativa = not c.ativa
    db.commit()
    return cacamba_out(db, c)


# ---------- motoristas ----------

def motorista_out(db: Session, m: Motorista) -> dict:
    tem_login = db.scalar(select(Usuario.id).where(Usuario.motorista_id == m.id)) is not None
    return {"id": m.id, "nome": m.nome, "placa": m.placa, "ativo": m.ativo, "tem_login": tem_login}


def _placa(placa: str) -> str:
    try:
        return validar_placa(placa)
    except RegraViolada as e:
        raise HTTPException(400, str(e))


@router.get("/motoristas/todos")
def listar_todos_motoristas(u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    _tipo(u, "transportadora", "motoristas")
    ms = db.scalars(select(Motorista).where(Motorista.transportadora_id == u.empresa_id).order_by(Motorista.nome))
    return [motorista_out(db, m) for m in ms]


@router.post("/motoristas", status_code=201)
def criar_motorista(d: MotoristaDados, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    _tipo(u, "transportadora", "motoristas")
    m = Motorista(nome=_limpo(d.nome), placa=_placa(d.placa), transportadora_id=u.empresa_id)
    db.add(m)
    db.commit()
    return motorista_out(db, m)


@router.put("/motoristas/{motorista_id}")
def editar_motorista(motorista_id: int, d: MotoristaDados, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    _tipo(u, "transportadora", "motoristas")
    m = db.get(Motorista, motorista_id)
    if not m or m.transportadora_id != u.empresa_id:
        raise HTTPException(404, "Motorista não encontrado.")
    m.nome, m.placa = _limpo(d.nome), _placa(d.placa)
    db.commit()
    return motorista_out(db, m)


@router.post("/motoristas/{motorista_id}/ativo")
def alternar_motorista_ativo(motorista_id: int, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    _tipo(u, "transportadora", "motoristas")
    m = db.get(Motorista, motorista_id)
    if not m or m.transportadora_id != u.empresa_id:
        raise HTTPException(404, "Motorista não encontrado.")
    if m.ativo and db.scalar(select(Ordem).where(Ordem.motorista_id == m.id, Ordem.status.in_(["aceito", "instalada"]))):
        raise HTTPException(400, f"{m.nome} tem viagens em andamento. Passe-as para outro motorista antes.")
    m.ativo = not m.ativo
    # Motorista desativado não entra mais no sistema.
    for us in db.scalars(select(Usuario).where(Usuario.motorista_id == m.id)):
        us.ativo = m.ativo
    db.commit()
    return motorista_out(db, m)


# ---------- usuários ----------

def usuario_lista_out(x: Usuario) -> dict:
    return {"id": x.id, "nome": x.nome, "email": x.email, "papel": x.papel, "ativo": x.ativo,
            "motorista_id": x.motorista_id}


@router.get("/usuarios")
def listar_usuarios(u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    _admin(u)
    us = db.scalars(select(Usuario).where(Usuario.empresa_id == u.empresa_id).order_by(Usuario.nome))
    return [usuario_lista_out(x) for x in us]


def _senha(senha: str) -> None:
    try:
        validar_senha_nova(senha)
    except RegraViolada as e:
        raise HTTPException(400, str(e))


@router.post("/usuarios", status_code=201)
def criar_usuario(d: NovoUsuario, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    _admin(u)
    try:
        email = validar_email(d.email)
    except RegraViolada as e:
        raise HTTPException(400, str(e))
    if db.scalar(select(Usuario).where(Usuario.email == email)):
        raise HTTPException(400, "Já existe uma conta com esse e-mail.")
    _senha(d.senha)
    motorista_id = None
    if d.papel == "motorista":
        if u.empresa.tipo != "transportadora":
            raise HTTPException(400, "Só a locadora tem usuários motoristas.")
        m = db.get(Motorista, d.motorista_id or 0)
        if not m or m.transportadora_id != u.empresa_id:
            raise HTTPException(400, "Escolha qual motorista da frota é essa pessoa.")
        if db.scalar(select(Usuario).where(Usuario.motorista_id == m.id)):
            raise HTTPException(400, f"{m.nome} já tem login.")
        motorista_id = m.id
    novo = Usuario(nome=_limpo(d.nome), email=email, senha_hash=hash_senha(d.senha), papel=d.papel,
                   empresa_id=u.empresa_id, motorista_id=motorista_id)
    db.add(novo)
    db.commit()
    return usuario_lista_out(novo)


@router.patch("/usuarios/{usuario_id}")
def editar_usuario(usuario_id: int, d: EdicaoUsuario, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    _admin(u)
    x = db.get(Usuario, usuario_id)
    if not x or x.empresa_id != u.empresa_id:
        raise HTTPException(404, "Usuário não encontrado.")
    if x.id == u.id and (d.ativo is False or (d.papel and d.papel != "admin")):
        raise HTTPException(400, "Você não pode desativar nem tirar o administrador da sua própria conta.")
    if d.papel and d.papel != x.papel and "motorista" in (d.papel, x.papel):
        raise HTTPException(400, "Para virar motorista (ou deixar de ser), crie uma conta nova.")
    if d.nome:
        x.nome = _limpo(d.nome)
    if d.papel:
        x.papel = d.papel
    if d.ativo is not None:
        x.ativo = d.ativo
    if d.nova_senha:
        _senha(d.nova_senha)
        x.senha_hash = hash_senha(d.nova_senha)
    if d.ativo is False or d.nova_senha:
        for s in db.scalars(select(Sessao).where(Sessao.usuario_id == x.id)):
            db.delete(s)  # derruba os logins abertos dessa pessoa
    db.commit()
    return usuario_lista_out(x)


@router.post("/auth/senha")
def trocar_minha_senha(d: TrocaSenha, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db),
                       authorization: str | None = Header(default=None)):
    if not verificar_senha(d.atual, u.senha_hash):
        raise HTTPException(400, "A senha atual está errada.")
    if d.atual == d.nova:
        raise HTTPException(400, "A nova senha precisa ser diferente da atual.")
    _senha(d.nova)
    u.senha_hash = hash_senha(d.nova)
    # Senha nova derruba as outras sessões abertas (outro computador, celular perdido).
    atual = hash_token((authorization or "")[7:].strip())
    for s in db.scalars(select(Sessao).where(Sessao.usuario_id == u.id, Sessao.token_hash != atual)):
        db.delete(s)
    db.commit()
    return {"ok": True}
