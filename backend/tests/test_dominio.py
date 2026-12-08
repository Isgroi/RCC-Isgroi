"""Testes das regras. Rodam sem banco e sem servidor: `pytest tests/test_dominio.py`."""
from datetime import datetime, timedelta

import pytest

from app.dominio.documentos import avaliar_documentos, mtr_exigido
from app.dominio.mtr import (URL_PRODUCAO, ClienteSigorHomologacao, DadosMTR, SimuladorMTR,
                             criar_emissor, pode_emitir_mtr)
from app.dominio.ordens import (RegraViolada, Status, TipoEmpresa, comprovada, dias_na_obra,
                                proximo_status, situacao_cacamba, validar_pedido,
                                validar_recebimento, validar_retirada)

T, C, D = TipoEmpresa.TRANSPORTADORA, TipoEmpresa.CONSTRUTORA, TipoEmpresa.DESTINADOR


def test_ciclo_completo_da_caçamba():
    s = Status.SOLICITADO
    s = proximo_status(s, "aceitar", T)
    s = proximo_status(s, "instalar", T)
    s = proximo_status(s, "retirar", T)
    s = proximo_status(s, "receber", D)
    assert s == Status.RECEBIDA


def test_so_a_transportadora_aceita():
    with pytest.raises(RegraViolada, match="transportadora"):
        proximo_status(Status.SOLICITADO, "aceitar", C)


def test_so_o_destino_recebe():
    with pytest.raises(RegraViolada, match="destinador"):
        proximo_status(Status.RETIRADA, "receber", T)


def test_nao_pula_etapa():
    with pytest.raises(RegraViolada, match="precisa estar em 'instalada'"):
        proximo_status(Status.ACEITO, "retirar", T)


def test_cancelamento():
    assert proximo_status(Status.ACEITO, "cancelar", C) == Status.CANCELADA
    with pytest.raises(RegraViolada):
        proximo_status(Status.INSTALADA, "cancelar", C)
    with pytest.raises(RegraViolada):
        proximo_status(Status.SOLICITADO, "cancelar", D)


def test_validacoes_de_dados():
    validar_pedido("A", 4)
    with pytest.raises(RegraViolada):
        validar_pedido("E", 4)
    validar_retirada(4, "A", 4)
    with pytest.raises(RegraViolada):
        validar_retirada(0, "A", 4)
    with pytest.raises(RegraViolada):
        validar_retirada(9, "A", 4)
    validar_recebimento(None)
    with pytest.raises(RegraViolada):
        validar_recebimento(-5)


def test_situacao_da_caçamba():
    assert situacao_cacamba(False, None) == "disponivel"
    assert situacao_cacamba(True, None) == "manutencao"
    assert situacao_cacamba(False, "aceito") == "reservada"
    assert situacao_cacamba(False, "instalada", dias=3) == "na_obra"
    assert situacao_cacamba(False, "instalada", dias=9) == "prazo_vencido"
    assert situacao_cacamba(False, "retirada") == "em_transporte"
    agora = datetime(2026, 11, 10, 12)
    assert dias_na_obra(agora - timedelta(days=8, hours=2), agora) == 8


def test_viagem_comprovada():
    assert comprovada("recebida", "2026/1", False, None)
    assert not comprovada("recebida", None, False, None)
    assert not comprovada("recebida", "2026/1", True, None)
    assert comprovada("recebida", "2026/1", True, "SIM-1")
    assert not comprovada("retirada", "2026/1", False, None)


def test_documentos_em_jundiai():
    r = avaliar_documentos("A", False, "Jundiaí")
    docs = {d["sigla"]: d["situacao"] for d in r["documentos"]}
    assert docs == {"CTR": "exigido", "MTR": "nao_exigido", "CDF": "nao_exigido"}
    assert r["versao_regras"]


def test_documentos_grande_gerador_e_classe_d():
    for classe, grande in (("A", True), ("D", False)):
        docs = {d["sigla"]: d["situacao"] for d in avaliar_documentos(classe, grande, "Jundiaí")["documentos"]}
        assert docs["MTR"] == "exigido" and docs["CDF"] == "exigido"
    assert mtr_exigido("D", False) and not mtr_exigido("B", False)


def test_municipio_desconhecido_pede_verificacao():
    docs = {d["sigla"]: d["situacao"] for d in avaliar_documentos("A", False, "Itupeva")["documentos"]}
    assert docs["CTR"] == "verificar"


def _dados():
    return DadosMTR("Construtora Alfa", "00.000.001/0001-91", "Rua Exemplo, 1200", "Transportadora Exemplo",
                    "00.000.010/0001-00", "João", "FTX-2B31", "ATT Jundiaí", "00.000.020/0001-00",
                    "17 09 04", "A", 4)


def test_mtr_simulado_nao_tem_validade():
    r = SimuladorMTR().emitir(_dados())
    assert r["numero"].startswith("SIM-") and r["valido"] is False and r["modo"] == "simulacao"


def test_so_o_gerador_emite_mtr():
    pode_emitir_mtr(C, "instalada")
    with pytest.raises(RegraViolada, match="construtora"):
        pode_emitir_mtr(T, "instalada")
    with pytest.raises(RegraViolada):
        pode_emitir_mtr(C, "recebida")


def test_producao_da_cetesb_e_bloqueada():
    with pytest.raises(RegraViolada, match="homologação"):
        ClienteSigorHomologacao("123", "senha", "1", base_url=URL_PRODUCAO)
    with pytest.raises(RegraViolada):
        criar_emissor("producao")
    with pytest.raises(RegraViolada, match="Faltam"):
        criar_emissor("homologacao")
    assert isinstance(criar_emissor("simulacao"), SimuladorMTR)
