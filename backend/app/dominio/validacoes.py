"""Validações de números e documentos.

- CNPJ e placa: regras públicas conhecidas, validadas de verdade.
- CTR, MTR e CDF: o formato oficial AINDA PRECISA SER CONFIRMADO com a Prefeitura de Jundiaí
  e com a CETESB. Os padrões ficam em PADROES (e podem ser trocados pelo .env) para facilitar
  a troca quando o formato real for confirmado.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass

from .ordens import RegraViolada


@dataclass(frozen=True)
class Padrao:
    regex: str
    exemplo: str
    descricao: str
    confirmado: bool


PADROES: dict[str, Padrao] = {
    # PROVISÓRIO. O CTR de Jundiaí sai do sistema Coletas Online da Prefeitura. A pesquisa indica
    # um número só de dígitos (ex.: 001245890), mas sem um comprovante real para conferir.
    # Aceita também o formato antigo de teste (ano/sequência) para não quebrar dados já gravados.
    "ctr": Padrao(os.getenv("PADRAO_CTR", r"^\d{6,12}$|^\d{4}/\d{6}$"), "001245890",
                  "só números, de 6 a 12 dígitos (formato provisório)", False),
    # O manual do SIGOR-MTR (CETESB, 30/03/2026) diz que o número é "sequencial e exclusivo,
    # determinado pelo sistema", sem dizer quantos dígitos. O MTR provisório (emitido quando o
    # sistema está fora do ar) leva a letra P antes do número, como no exemplo do manual: P2538.
    "mtr": Padrao(os.getenv("PADRAO_MTR", r"^P?\d{4,12}$"), "2611000123",
                  "só números, ou P e números no MTR provisório (ex.: P2538)", False),
    # PROVISÓRIO: confirmar com o SIGOR-MTR.
    "cdf": Padrao(os.getenv("PADRAO_CDF", r"^\d{4,12}$"), "123456",
                  "4 a 12 dígitos (formato provisório)", False),
    "placa": Padrao(r"^[A-Z]{3}-?\d[A-Z0-9]\d{2}$", "FTX-2B31",
                    "placa antiga (ABC-1234) ou Mercosul (ABC1D23)", True),
}


def _limpo(texto: str) -> str:
    return (texto or "").strip().upper()


def validar_padrao(tipo: str, valor: str) -> str:
    """Devolve o valor limpo ou levanta RegraViolada com uma mensagem que ensina o formato."""
    p = PADROES[tipo]
    v = _limpo(valor)
    if not re.fullmatch(p.regex, v):
        inicio = "Placa inválida" if tipo == "placa" else f"Número de {tipo.upper()} inválido"
        raise RegraViolada(f"{inicio}. Use {p.descricao}, por exemplo {p.exemplo}.")
    return v


def so_digitos(texto: str) -> str:
    return re.sub(r"\D", "", texto or "")


def cnpj_valido(cnpj: str) -> bool:
    d = so_digitos(cnpj)
    if len(d) != 14 or d == d[0] * 14:
        return False

    def digito(base: str, pesos: list[int]) -> str:
        resto = sum(int(n) * p for n, p in zip(base, pesos)) % 11
        return "0" if resto < 2 else str(11 - resto)

    p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    d1 = digito(d[:12], p1)
    d2 = digito(d[:12] + d1, [6] + p1)
    return d[12:] == d1 + d2


def formatar_cnpj(cnpj: str) -> str:
    d = so_digitos(cnpj)
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"


def validar_cnpj(cnpj: str) -> str:
    if not cnpj_valido(cnpj):
        raise RegraViolada("CNPJ inválido. Confira os números.")
    return formatar_cnpj(cnpj)


def cnpj_ficticio(raiz: int) -> str:
    """Gera um CNPJ com dígitos verificadores corretos para dados de TESTE (raiz 0000000x)."""
    base = f"{raiz:08d}0001"
    for _ in range(2):
        pesos = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2] if len(base) == 12 else [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        resto = sum(int(n) * p for n, p in zip(base, pesos)) % 11
        base += "0" if resto < 2 else str(11 - resto)
    return formatar_cnpj(base)


def validar_placa(placa: str) -> str:
    return validar_padrao("placa", placa)


EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validar_email(email: str) -> str:
    e = (email or "").strip().lower()
    if not EMAIL.fullmatch(e):
        raise RegraViolada("E-mail inválido.")
    return e


def validar_senha_nova(senha: str) -> None:
    if len(senha or "") < 8 or not re.search(r"[A-Za-z]", senha) or not re.search(r"\d", senha):
        raise RegraViolada("A senha precisa ter pelo menos 8 caracteres, com letras e números.")


def validar_massa(massa_kg: float | None) -> None:
    # Um caminhão de caçamba não carrega 40 t. Número acima disso é erro de digitação.
    if massa_kg is not None and not 0 < massa_kg <= 40000:
        raise RegraViolada("Peso fora do esperado. Informe em quilos (ex.: 5200), até 40.000 kg.")


def padroes_publicos() -> dict:
    return {k: {"exemplo": p.exemplo, "descricao": p.descricao, "confirmado": p.confirmado}
            for k, p in PADROES.items()}
