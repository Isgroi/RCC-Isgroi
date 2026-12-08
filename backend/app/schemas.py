"""Formato dos dados que chegam pela API (validados automaticamente)."""
from pydantic import BaseModel as _Base, Field, field_validator

MAIOR_ID = 2_147_483_647  # maior número que cabe num id do banco (PostgreSQL "integer")


class BaseModel(_Base):
    """Base de todos os formulários: recusa textos com o caractere nulo (\\0), que o
    PostgreSQL não aceita e que nenhum formulário de verdade manda."""

    @field_validator("*", mode="before")
    @classmethod
    def _sem_caractere_nulo(cls, v):
        if isinstance(v, str) and "\x00" in v:
            raise ValueError("texto com caractere inválido")
        return v


class NovoPedido(BaseModel):
    obra_id: int = Field(ge=1, le=MAIOR_ID)
    transportadora_id: int = Field(ge=1, le=MAIOR_ID)
    classe: str = Field(pattern="^[ABCD]$")
    capacidade_m3: float = Field(gt=0)


class Aceite(BaseModel):
    cacamba_id: int = Field(ge=1, le=MAIOR_ID)
    motorista_id: int = Field(ge=1, le=MAIOR_ID)


class Instalacao(BaseModel):
    observacao: str = Field(default="", max_length=500)
    foto_nome: str = Field(default="", max_length=200)


class Retirada(BaseModel):
    volume_m3: float = Field(gt=0)
    classe: str = Field(pattern="^[ABCD]$")
    destinador_id: int = Field(ge=1, le=MAIOR_ID)
    ctr_numero: str = Field(default="", max_length=40)


class Recebimento(BaseModel):
    massa_kg: float | None = None
    divergencia: str = Field(default="", max_length=1000)


class AnexoCTR(BaseModel):
    numero: str = Field(min_length=3, max_length=40)
    corrigir: bool = False  # True = trocar um número já registrado (fica marcado no histórico)
    motivo: str = Field(default="", max_length=300)  # obrigatório na correção


class ObraDados(BaseModel):
    nome: str = Field(min_length=3, max_length=160)
    endereco: str = Field(min_length=5, max_length=200)
    bairro: str = Field(min_length=2, max_length=80)
    municipio: str = Field(default="Jundiaí", min_length=2, max_length=80)
    grande_gerador: bool = False


class CacambaDados(BaseModel):
    codigo: str = Field(min_length=1, max_length=20)
    capacidade_m3: float = Field(gt=0, le=30)


class MotoristaDados(BaseModel):
    nome: str = Field(min_length=3, max_length=120)
    placa: str = Field(max_length=10)


class NovoUsuario(BaseModel):
    nome: str = Field(min_length=3, max_length=120)
    email: str = Field(max_length=160)
    papel: str = Field(pattern="^(admin|operador|motorista)$")
    senha: str
    motorista_id: int | None = Field(default=None, ge=1, le=MAIOR_ID)


class EdicaoUsuario(BaseModel):
    nome: str | None = Field(default=None, min_length=3, max_length=120)
    papel: str | None = Field(default=None, pattern="^(admin|operador|motorista)$")
    ativo: bool | None = None
    nova_senha: str | None = None


class TrocaSenha(BaseModel):
    atual: str
    nova: str
