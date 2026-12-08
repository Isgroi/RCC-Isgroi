"""Motor documental: quais documentos uma viagem de caçamba exige.

ATENÇÃO: regras SIMPLIFICADAS para o TCC, baseadas na pesquisa de nov/2026
(manual SIGOR-MTR da CETESB de 30/03/2026 e regras municipais de CTR).
Antes de usar de verdade, confirmar com a Prefeitura e a CETESB.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

VERSAO_REGRAS = "2026-11-simplificada"

# Municípios onde sabemos que existe CTR municipal para RCC em caçamba.
MUNICIPIOS_COM_CTR = {"jundiaí", "jundiai", "são paulo", "sao paulo"}


@dataclass
class Documento:
    sigla: str
    situacao: str   # "exigido", "nao_exigido" ou "verificar"
    motivo: str


def avaliar_documentos(classe: str, grande_gerador: bool, municipio: str) -> dict:
    docs: list[Documento] = []

    if municipio.strip().lower() in MUNICIPIOS_COM_CTR:
        docs.append(Documento("CTR", "exigido",
            f"Transporte de RCC em caçamba em {municipio} exige o CTR municipal, emitido pela transportadora."))
    else:
        docs.append(Documento("CTR", "verificar",
            f"Não temos a regra de {municipio} cadastrada. Verifique se o município exige CTR."))

    if classe == "D":
        mtr = Documento("MTR", "exigido", "Resíduo Classe D é perigoso e exige MTR no SIGOR-MTR.")
    elif grande_gerador:
        mtr = Documento("MTR", "exigido",
            "Construtora grande geradora (CONAMA 307) é obrigada a emitir MTR no SIGOR-MTR.")
    else:
        mtr = Documento("MTR", "nao_exigido",
            "RCC Classes A, B e C normalmente fica dispensado no SIGOR-MTR, salvo exigência estadual ou municipal.")
    docs.append(mtr)

    if mtr.situacao == "exigido":
        docs.append(Documento("CDF", "exigido", "Quando há MTR, o destino emite o CDF depois do recebimento."))
    else:
        docs.append(Documento("CDF", "nao_exigido", "Sem MTR, o CDF normalmente não é exigido."))

    return {
        "versao_regras": VERSAO_REGRAS,
        "documentos": [asdict(d) for d in docs],
        "aviso": "Regras simplificadas para o TCC. Confirme sempre nos órgãos oficiais.",
    }


def mtr_exigido(classe: str, grande_gerador: bool) -> bool:
    return classe == "D" or grande_gerador
