"""Regras puras da chave dos números e do lacre do histórico (rodam sem servidor)."""
from datetime import datetime

from app.dominio.auditoria import DadosEvento, chave_documento, conferir, lacrar


def test_mesma_chave_para_o_mesmo_numero_escrito_diferente():
    assert chave_documento("2026/000451") == chave_documento(" 2026-000451 ") == chave_documento("2026 000451")
    assert chave_documento("0002611000123") == chave_documento("2611000123")
    assert chave_documento("p2538") == chave_documento("P-2538")
    assert chave_documento("2026/000451") != chave_documento("2026/000452")
    assert chave_documento("") is None and chave_documento(None) is None


def test_lacre_denuncia_qualquer_alteracao():
    q = datetime(2026, 11, 16, 10, 0, 0)
    evs = [DadosEvento(1, "solicitado", 1, "Construtora Alfa", "", q),
           DadosEvento(1, "retirada", 3, "Motorista", "CTR 2026/000451", q)]
    lacres, ant = [], ""
    for e in evs:
        ant = lacrar("segredo", ant, e)
        lacres.append(ant)
    assert conferir("segredo", list(zip(evs, lacres))) is None
    trocado = DadosEvento(1, "retirada", 3, "Motorista", "CTR 2026/999999", q)
    assert conferir("segredo", [(evs[0], lacres[0]), (trocado, lacres[1])]) == 1   # número trocado
    assert conferir("segredo", [(evs[1], lacres[1])]) == 0                          # passo apagado
    assert conferir("outra-chave", list(zip(evs, lacres))) == 0                     # sem a chave não refaz


