"""Senhas, sessões e proteção contra tentativas repetidas de login.

Usa só a biblioteca padrão do Python (hashlib/secrets), sem dependências extras.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import time

ITERACOES = 390_000  # PBKDF2-SHA256


def hash_senha(senha: str) -> str:
    sal = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), sal, ITERACOES)
    return f"pbkdf2_sha256${ITERACOES}${sal.hex()}${dk.hex()}"


def verificar_senha(senha: str, guardado: str) -> bool:
    try:
        alg, it, sal, dk = guardado.split("$")
        if alg != "pbkdf2_sha256":
            return False
        calc = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), bytes.fromhex(sal), int(it))
        return hmac.compare_digest(calc.hex(), dk)
    except (ValueError, AttributeError):
        return False


def novo_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    # Guardamos só o hash do token. Quem ler o banco não consegue entrar como o usuário.
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class LimiteTentativas:
    """Bloqueia o e-mail por alguns minutos depois de muitas senhas erradas."""

    def __init__(self, maximo: int = 5, janela_s: int = 15 * 60):
        self.maximo, self.janela = maximo, janela_s
        self._falhas: dict[str, list[float]] = {}

    def _recentes(self, chave: str, agora: float) -> list[float]:
        lista = [t for t in self._falhas.get(chave, []) if agora - t < self.janela]
        self._falhas[chave] = lista
        return lista

    def bloqueado(self, chave: str, agora: float | None = None) -> bool:
        return len(self._recentes(chave, agora or time.time())) >= self.maximo

    def falhou(self, chave: str, agora: float | None = None) -> None:
        agora = agora or time.time()
        self._recentes(chave, agora).append(agora)

    def acertou(self, chave: str) -> None:
        self._falhas.pop(chave, None)
