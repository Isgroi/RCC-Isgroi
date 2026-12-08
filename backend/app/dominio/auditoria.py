"""Lacre do histórico e chave dos números de documento.

Duas defesas contra burla:

1. Chave do número: "2026/000451", "2026-000451" e " 2026 000451 " são o MESMO documento.
   A chave tira tudo que não é letra ou número e os zeros à esquerda, para que ninguém
   use o mesmo CTR ou MTR em duas viagens só mudando a escrita.

2. Lacre do histórico: cada evento de uma ordem guarda um código (HMAC-SHA256) calculado a
   partir do evento anterior e de uma chave secreta do servidor. Se alguém mexer direto no
   banco (apagar um passo, trocar um número, mudar a data), o lacre não bate mais e o sistema
   mostra que o histórico foi adulterado. Sem a chave secreta não dá para refazer o lacre.
"""
from __future__ import annotations

import hashlib
import hmac
import re
from dataclasses import dataclass
from datetime import datetime


def chave_documento(numero: str | None) -> str | None:
    """Forma canônica de um número de documento, usada para achar repetições."""
    if not numero:
        return None
    k = re.sub(r"[^A-Z0-9]", "", numero.upper()).lstrip("0")
    return k or None


@dataclass(frozen=True)
class DadosEvento:
    ordem_id: int
    tipo: str
    autor_empresa_id: int
    autor: str
    detalhe: str
    quando: datetime


def _texto(e: DadosEvento) -> str:
    quando = e.quando.replace(tzinfo=None).isoformat(timespec="seconds")
    return "|".join([str(e.ordem_id), e.tipo, str(e.autor_empresa_id), e.autor, e.detalhe or "", quando])


def lacrar(segredo: str, anterior: str, e: DadosEvento) -> str:
    """Lacre deste evento, encadeado ao lacre do evento anterior da mesma ordem."""
    msg = (anterior + "\n" + _texto(e)).encode("utf-8")
    return hmac.new(segredo.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def conferir(segredo: str, eventos: list[tuple[DadosEvento, str]]) -> int | None:
    """Recebe os eventos de uma ordem em ordem e devolve a posição do primeiro lacre que
    não bate (0, 1, 2...) ou None se o histórico está íntegro."""
    anterior = ""
    for i, (e, lacre) in enumerate(eventos):
        esperado = lacrar(segredo, anterior, e)
        if not hmac.compare_digest(esperado, lacre or ""):
            return i
        anterior = lacre
    return None
