"""Tabelas do banco. A caçamba e a ordem (viagem) são entidades separadas."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from .database import Base
from .dominio.auditoria import chave_documento


def agora() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Empresa(Base):
    __tablename__ = "empresas"
    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(160))
    cnpj: Mapped[str] = mapped_column(String(20), unique=True)
    tipo: Mapped[str] = mapped_column(String(20))  # construtora | transportadora | destinador
    # Só para destinador: att (Área de Transbordo e Triagem) | usina (reciclagem) | aterro_inertes
    categoria: Mapped[str | None] = mapped_column(String(20), nullable=True)
    municipio: Mapped[str] = mapped_column(String(80), default="Jundiaí")


class Obra(Base):
    __tablename__ = "obras"
    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(160))
    endereco: Mapped[str] = mapped_column(String(200))
    bairro: Mapped[str] = mapped_column(String(80))
    municipio: Mapped[str] = mapped_column(String(80), default="Jundiaí")
    grande_gerador: Mapped[bool] = mapped_column(Boolean, default=False)
    construtora_id: Mapped[int] = mapped_column(ForeignKey("empresas.id"))
    construtora: Mapped[Empresa] = relationship()


class Cacamba(Base):
    __tablename__ = "cacambas"
    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(20))
    capacidade_m3: Mapped[float] = mapped_column(Float)
    em_manutencao: Mapped[bool] = mapped_column(Boolean, default=False)
    ativa: Mapped[bool] = mapped_column(Boolean, default=True)  # desativada = saiu da frota
    transportadora_id: Mapped[int] = mapped_column(ForeignKey("empresas.id"))


class Motorista(Base):
    __tablename__ = "motoristas"
    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120))
    placa: Mapped[str] = mapped_column(String(10))
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    transportadora_id: Mapped[int] = mapped_column(ForeignKey("empresas.id"))


class Ordem(Base):
    """Uma viagem: do pedido da obra até o recebimento no destino."""
    __tablename__ = "ordens"
    id: Mapped[int] = mapped_column(primary_key=True)
    obra_id: Mapped[int] = mapped_column(ForeignKey("obras.id"))
    transportadora_id: Mapped[int] = mapped_column(ForeignKey("empresas.id"))
    destinador_id: Mapped[int | None] = mapped_column(ForeignKey("empresas.id"), nullable=True)
    classe: Mapped[str] = mapped_column(String(1))
    capacidade_m3: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(20), default="solicitado")
    cacamba_id: Mapped[int | None] = mapped_column(ForeignKey("cacambas.id"), nullable=True)
    motorista_id: Mapped[int | None] = mapped_column(ForeignKey("motoristas.id"), nullable=True)
    volume_m3: Mapped[float | None] = mapped_column(Float, nullable=True)   # volume declarado
    massa_kg: Mapped[float | None] = mapped_column(Float, nullable=True)    # só com pesagem real
    ctr_numero: Mapped[str | None] = mapped_column(String(40), nullable=True)
    mtr_numero: Mapped[str | None] = mapped_column(String(40), nullable=True)
    mtr_modo: Mapped[str | None] = mapped_column(String(20), nullable=True)
    cdf_numero: Mapped[str | None] = mapped_column(String(40), nullable=True)
    # Chaves canônicas dos números (ver dominio/auditoria.py). O banco não deixa o mesmo CTR
    # ou MTR aparecer em duas ordens, mesmo que duas pessoas tentem ao mesmo tempo.
    ctr_chave: Mapped[str | None] = mapped_column(String(40), nullable=True, unique=True)
    mtr_chave: Mapped[str | None] = mapped_column(String(40), nullable=True, unique=True)
    cdf_chave: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    divergencia: Mapped[str | None] = mapped_column(Text, nullable=True)
    instalada_em: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)
    # Igual a cacamba_id enquanto a ordem está ativa (aceita, instalada ou retirada); vazio depois.
    # Única no banco: a mesma caçamba não fica em duas ordens ativas, nem com duas pessoas
    # aceitando pedidos ao mesmo tempo.
    cacamba_em_uso: Mapped[int | None] = mapped_column(Integer, nullable=True, unique=True)
    # Número de versão: se duas pessoas mexerem na mesma ordem ao mesmo tempo, a segunda é recusada
    # em vez de apagar o que a primeira fez.
    versao: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    __mapper_args__ = {"version_id_col": versao}

    @validates("ctr_numero", "mtr_numero", "cdf_numero")
    def _guardar_chave(self, campo: str, valor: str | None) -> str | None:
        setattr(self, campo.replace("_numero", "_chave"), chave_documento(valor))
        return valor

    obra: Mapped[Obra] = relationship()
    transportadora: Mapped[Empresa] = relationship(foreign_keys=[transportadora_id])
    destinador: Mapped[Empresa | None] = relationship(foreign_keys=[destinador_id])
    cacamba: Mapped[Cacamba | None] = relationship()
    motorista: Mapped[Motorista | None] = relationship()
    eventos: Mapped[list["Evento"]] = relationship(order_by="Evento.id", cascade="all, delete-orphan")

    @property
    def codigo(self) -> str:
        return f"OS-{self.id:04d}"


class Evento(Base):
    """Trilha de auditoria: quem fez o quê e quando. Nunca é apagada."""
    __tablename__ = "eventos"
    id: Mapped[int] = mapped_column(primary_key=True)
    ordem_id: Mapped[int] = mapped_column(ForeignKey("ordens.id"))
    tipo: Mapped[str] = mapped_column(String(30))
    autor_empresa_id: Mapped[int] = mapped_column(Integer)
    autor: Mapped[str] = mapped_column(String(160))
    detalhe: Mapped[str] = mapped_column(Text, default="")
    quando: Mapped[datetime] = mapped_column(DateTime, default=agora)
    lacre: Mapped[str] = mapped_column(String(64), default="")


class Usuario(Base):
    """Pessoa que entra no sistema. Pertence a uma empresa e tem um papel."""
    __tablename__ = "usuarios"
    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    senha_hash: Mapped[str] = mapped_column(String(200))
    papel: Mapped[str] = mapped_column(String(20), default="operador")  # admin | operador | motorista
    empresa_id: Mapped[int] = mapped_column(ForeignKey("empresas.id"))
    motorista_id: Mapped[int | None] = mapped_column(ForeignKey("motoristas.id"), nullable=True)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    empresa: Mapped[Empresa] = relationship()


class Sessao(Base):
    """Login ativo. Guardamos só o hash do token."""
    __tablename__ = "sessoes"
    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)
    expira_em: Mapped[datetime] = mapped_column(DateTime)
    usuario: Mapped[Usuario] = relationship()


class Arquivo(Base):
    """Foto ou PDF ligado a uma ordem (foto da caçamba, CTR, MTR, CDF, ticket da balança)."""
    __tablename__ = "arquivos"
    id: Mapped[int] = mapped_column(primary_key=True)
    ordem_id: Mapped[int] = mapped_column(ForeignKey("ordens.id"), index=True)
    tipo: Mapped[str] = mapped_column(String(30))
    formato: Mapped[str] = mapped_column(String(10))
    nome_original: Mapped[str] = mapped_column(String(200))
    caminho: Mapped[str] = mapped_column(String(300))
    tamanho: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))
    enviado_por: Mapped[str] = mapped_column(String(200))
    empresa_id: Mapped[int] = mapped_column(Integer)
    quando: Mapped[datetime] = mapped_column(DateTime, default=agora)


class Meta(Base):
    """Informações internas, como a versão da estrutura do banco."""
    __tablename__ = "meta"
    chave: Mapped[str] = mapped_column(String(40), primary_key=True)
    valor: Mapped[str] = mapped_column(String(200))


# ---------- lacre do histórico ----------
# Depois que um evento é gravado (e já tem id e ordem_id), calcula o lacre encadeado ao evento
# anterior da mesma ordem. Fica aqui para valer em qualquer lugar que crie eventos.
from sqlalchemy import event as _sa_event, select as _select  # noqa: E402
from sqlalchemy.orm import Session as _Session  # noqa: E402

from .dominio.auditoria import DadosEvento, lacrar  # noqa: E402


def dados_evento(ev: "Evento") -> DadosEvento:
    return DadosEvento(ev.ordem_id, ev.tipo, ev.autor_empresa_id, ev.autor, ev.detalhe or "", ev.quando)


@_sa_event.listens_for(_Session, "after_flush")
def _anotar_eventos_novos(session, _ctx):
    novos = [o for o in session.new if isinstance(o, Evento)]
    if novos:
        session.info.setdefault("_lacrar", []).extend(novos)


@_sa_event.listens_for(_Session, "after_flush_postexec")
def _lacrar_eventos(session, _ctx):
    pendentes = session.info.pop("_lacrar", None)
    if not pendentes:
        return
    from .config import SEGREDO_AUDITORIA
    ultimo: dict[int, str] = {}
    with session.no_autoflush:
        for ev in sorted(pendentes, key=lambda e: e.id):
            if ev.ordem_id not in ultimo:
                ultimo[ev.ordem_id] = session.execute(
                    _select(Evento.lacre).where(Evento.ordem_id == ev.ordem_id, Evento.id < ev.id)
                    .order_by(Evento.id.desc()).limit(1)).scalar() or ""
            ev.lacre = lacrar(SEGREDO_AUDITORIA, ultimo[ev.ordem_id], dados_evento(ev))
            ultimo[ev.ordem_id] = ev.lacre


_STATUS_ATIVOS = {"aceito", "instalada", "retirada"}


@_sa_event.listens_for(_Session, "before_flush")
def _marcar_cacamba_em_uso(session, _ctx, _instancias):
    for o in list(session.new) + list(session.dirty):
        if isinstance(o, Ordem):
            cid = o.cacamba.id if o.cacamba is not None else o.cacamba_id
            novo = cid if (cid and o.status in _STATUS_ATIVOS) else None
            if o.cacamba_em_uso != novo:
                o.cacamba_em_uso = novo
