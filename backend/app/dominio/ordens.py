"""Regras do ciclo de uma ordem de serviço (uma viagem de caçamba).

Este arquivo não depende de banco de dados nem de servidor web.
Por isso dá para testar as regras sozinhas, com `pytest tests/test_dominio.py`.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum


class Status(str, Enum):
    SOLICITADO = "solicitado"   # a obra pediu a caçamba
    ACEITO = "aceito"           # a locadora escolheu caçamba e motorista
    INSTALADA = "instalada"     # a caçamba está na obra
    RETIRADA = "retirada"       # saiu da obra a caminho do destino
    RECEBIDA = "recebida"       # o destino confirmou o recebimento
    CANCELADA = "cancelada"


class TipoEmpresa(str, Enum):
    CONSTRUTORA = "construtora"        # gerador do resíduo
    TRANSPORTADORA = "transportadora"  # empresa de caçambas
    DESTINADOR = "destinador"          # ATT, usina ou aterro


class RegraViolada(Exception):
    """Ação proibida pelas regras do negócio. A API devolve isso como erro 400/403."""


CLASSES = {"A", "B", "C", "D"}  # CONAMA 307/2002

# ação -> (status exigido, novo status, quem pode fazer)
ACOES: dict[str, tuple[Status, Status, TipoEmpresa]] = {
    "aceitar": (Status.SOLICITADO, Status.ACEITO, TipoEmpresa.TRANSPORTADORA),
    "instalar": (Status.ACEITO, Status.INSTALADA, TipoEmpresa.TRANSPORTADORA),
    "retirar": (Status.INSTALADA, Status.RETIRADA, TipoEmpresa.TRANSPORTADORA),
    "receber": (Status.RETIRADA, Status.RECEBIDA, TipoEmpresa.DESTINADOR),
}

PODE_CANCELAR = {Status.SOLICITADO, Status.ACEITO}
ATIVOS = {Status.ACEITO, Status.INSTALADA, Status.RETIRADA}


def proximo_status(atual: Status | str, acao: str, ator: TipoEmpresa | str) -> Status:
    """Devolve o novo status ou levanta RegraViolada explicando o motivo."""
    atual, ator = Status(atual), TipoEmpresa(ator)
    if acao == "cancelar":
        if ator == TipoEmpresa.DESTINADOR:
            raise RegraViolada("O destino não pode cancelar uma ordem.")
        if atual not in PODE_CANCELAR:
            raise RegraViolada("Só dá para cancelar antes de a caçamba ser instalada.")
        return Status.CANCELADA
    if acao not in ACOES:
        raise RegraViolada(f"Ação desconhecida: {acao}.")
    exigido, novo, quem = ACOES[acao]
    if ator != quem:
        raise RegraViolada(f"Só a {quem.value} pode {acao} a caçamba.")
    if atual != exigido:
        raise RegraViolada(f"Para {acao}, a ordem precisa estar em '{exigido.value}', mas está em '{atual.value}'.")
    return novo


def validar_pedido(classe: str, capacidade_m3: float) -> None:
    if classe not in CLASSES:
        raise RegraViolada("Classe do resíduo deve ser A, B, C ou D.")
    if not 1 <= capacidade_m3 <= 30:
        raise RegraViolada("Capacidade da caçamba deve ficar entre 1 e 30 m³.")


def validar_retirada(volume_m3: float, classe: str, capacidade_m3: float) -> None:
    if classe not in CLASSES:
        raise RegraViolada("Classe do resíduo deve ser A, B, C ou D.")
    if volume_m3 <= 0:
        raise RegraViolada("Informe o volume retirado.")
    if volume_m3 > capacidade_m3 * 1.2:
        raise RegraViolada("O volume informado passa muito da capacidade da caçamba. Confira o número.")


def validar_recebimento(massa_kg: float | None) -> None:
    # Peso só entra com pesagem real. Nunca convertemos m³ em kg sem balança.
    if massa_kg is not None and massa_kg <= 0:
        raise RegraViolada("O peso precisa ser maior que zero, ou deixe em branco se não houve pesagem.")


def dias_na_obra(instalada_em: datetime | None, agora: datetime) -> int:
    if instalada_em is None:
        return 0
    return max(0, (agora - instalada_em).days)


def situacao_cacamba(em_manutencao: bool, status_ativo: Status | str | None,
                     dias: int = 0, prazo_dias: int = 7) -> str:
    """Situação da caçamba, calculada a partir da ordem ativa dela (se houver)."""
    if status_ativo:
        s = Status(status_ativo)
        if s == Status.ACEITO:
            return "reservada"
        if s == Status.INSTALADA:
            return "prazo_vencido" if dias > prazo_dias else "na_obra"
        if s == Status.RETIRADA:
            return "em_transporte"
    return "manutencao" if em_manutencao else "disponivel"


def comprovada(status: Status | str, ctr_numero: str | None,
               mtr_exigido: bool, mtr_numero: str | None) -> bool:
    """Viagem totalmente comprovada: recebida, com CTR e, quando exigido, com MTR."""
    if Status(status) != Status.RECEBIDA or not ctr_numero:
        return False
    return bool(mtr_numero) or not mtr_exigido
