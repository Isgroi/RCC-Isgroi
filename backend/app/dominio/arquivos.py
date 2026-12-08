"""Checagem de arquivos enviados (fotos e PDFs).

O tipo é descoberto pelos primeiros bytes do arquivo, não pelo nome. Assim um arquivo
renomeado para ".pdf" não passa se não for PDF de verdade.
"""
from __future__ import annotations

import hashlib

from .ordens import RegraViolada

TAMANHO_MAXIMO = 10 * 1024 * 1024  # 10 MB

# tipo do anexo -> quem pode enviar -> formatos aceitos
TIPOS_ANEXO = {
    "foto_instalacao": ("transportadora", {"jpeg", "png"}),
    "foto_retirada": ("transportadora", {"jpeg", "png"}),
    "ctr": ("transportadora", {"pdf", "jpeg", "png"}),
    "mtr": ("construtora", {"pdf"}),
    "cdf": ("destinador", {"pdf"}),
    "ticket_balanca": ("destinador", {"pdf", "jpeg", "png"}),
}

MIME = {"jpeg": "image/jpeg", "png": "image/png", "pdf": "application/pdf"}


def detectar_formato(inicio: bytes) -> str | None:
    if inicio.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if inicio.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if inicio.startswith(b"%PDF-"):
        return "pdf"
    return None


def validar_anexo(tipo: str, tipo_empresa: str, conteudo: bytes) -> tuple[str, str]:
    """Devolve (formato, sha256) ou levanta RegraViolada."""
    if tipo not in TIPOS_ANEXO:
        raise RegraViolada("Tipo de anexo desconhecido.")
    quem, aceitos = TIPOS_ANEXO[tipo]
    if tipo_empresa != quem:
        raise RegraViolada(f"Só a {quem} envia esse anexo.")
    if not conteudo:
        raise RegraViolada("O arquivo está vazio.")
    if len(conteudo) > TAMANHO_MAXIMO:
        raise RegraViolada("Arquivo maior que 10 MB. Diminua a foto ou o PDF.")
    formato = detectar_formato(conteudo[:8])
    if formato not in aceitos:
        nomes = ", ".join(sorted(f.upper() for f in aceitos))
        raise RegraViolada(f"Formato não aceito para esse anexo. Envie {nomes}.")
    return formato, hashlib.sha256(conteudo).hexdigest()
