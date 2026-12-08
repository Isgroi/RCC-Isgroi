"""Contas do painel da construtora, conferidas na mão (sem servidor)."""
from datetime import datetime, timedelta

from app.dominio.indicadores import Viagem, calcular

HOJE = datetime(2026, 11, 16, 12, 0)  # uma segunda-feira


def v(obra, status, classe="A", m3=4.0, kg=None, destino="Usina", dias_atras=3, na_obra=2,
      ctr=True, exige=False, mtr=False):
    ret = HOJE - timedelta(days=dias_atras)
    return Viagem(obra, status, classe, m3 if status in ("retirada", "recebida") else None, kg, destino, "Usina",
                  ret - timedelta(days=na_obra), ret if status in ("retirada", "recebida") else None,
                  ctr, exige, mtr, status == "recebida" and ctr and (mtr or not exige))


def test_totais_e_comprovacao():
    r = calcular([v(1, "recebida", kg=5000), v(1, "recebida", "B", 2, ctr=False), v(2, "retirada", m3=5),
                  v(2, "instalada"), v(1, "recebida", dias_atras=200)], HOJE, dias=90)
    t = r["totais"]
    assert t["viagens"] == 3 and t["m3"] == 11 and t["toneladas"] == 5.0
    assert t["recebidas"] == 2 and t["comprovadas"] == 1 and t["comprovadas_pct"] == 50   # uma sem CTR
    assert t["dias_medios_na_obra"] == 2.0
    assert r["por_classe"] == {"A": 9.0, "B": 2.0, "C": 0.0, "D": 0.0}
    assert t["reaproveitavel_pct"] == 82                                                  # 9 de 11 m³
    assert r["por_obra"][1]["sem_ctr"] == 1 and r["por_obra"][2]["na_obra_agora"] == 1


def test_mtr_pendente_e_semanas():
    r = calcular([v(3, "instalada", exige=True), v(3, "recebida", exige=True, mtr=True, dias_atras=5)], HOJE)
    assert r["por_obra"][3]["sem_mtr"] == 1
    assert len(r["semanas"]) == 10 and r["semanas"][-1]["inicio"] == "2026-11-16"
    assert r["semanas"][-2]["m3"] == 4.0 and r["semanas"][-2]["viagens"] == 1          # a de quarta, dia 11


def test_sem_viagens_nao_quebra():
    t = calcular([], HOJE)["totais"]
    assert t["viagens"] == 0 and t["comprovadas_pct"] is None and t["dias_medios_na_obra"] is None


def vl(cac, status, inst_dias, ret_dias=None, ctr=True, construtora="Bertolazzi", motorista="João", m3=4.0):
    inst = HOJE - timedelta(days=inst_dias)
    ret = HOJE - timedelta(days=ret_dias) if ret_dias is not None else None
    return Viagem(1, status, "A", m3 if ret else None, None, "ATT", "ATT", inst, ret, ctr, False, False,
                  status == "recebida" and ctr, construtora=construtora, cacamba=cac, motorista=motorista)


def test_locadora_ocupacao_giro_e_cacamba_parada():
    from app.dominio.indicadores import calcular_locadora
    vs = [vl("RV01", "recebida", 20, 10),                    # 10 dias em obra no período
          vl("RV01", "instalada", 5),                        # mais 5 dias, e está em uso agora
          vl("RV02", "recebida", 60, 50, ctr=False),         # 10 dias, mas há 50 dias sem sair: parada
          vl("RV03", "recebida", 200, 195)]                  # fora do período de 30 dias
    r = calcular_locadora(vs, ["RV01", "RV02", "RV03"], HOJE, dias=30, parada_dias=15)
    t = r["totais"]
    assert t["viagens"] == 1 and t["frota"] == 3 and t["em_uso"] == 1
    assert t["ocupacao_pct"] == round(100 * 15 / 90)        # 15 caçamba-dias em 3 × 30
    assert t["dias_medios_na_obra"] == 10.0 and t["sem_ctr"] == 1 and t["paradas"] == 2
    rv = {c["codigo"]: c for c in r["por_cacamba"]}
    assert rv["RV01"]["em_uso"] and rv["RV01"]["parada_dias"] is None and rv["RV02"]["parada_dias"] == 50


def test_destino_toneladas_densidade_e_cdf_pendente():
    from app.dominio.indicadores import calcular_destino
    base = dict(obra_id=1, classe="A", destino="ATT", destino_tipo="ATT", instalada_em=None, retirada_em=None,
                tem_ctr=True, mtr_exigido=False, comprovada=True)
    vs = [Viagem(status="recebida", volume_m3=4, massa_kg=5200, tem_mtr=True, tem_cdf=False, construtora="A",
                 recebida_em=HOJE - timedelta(days=2), divergencia=True, **base),
          Viagem(status="recebida", volume_m3=5, massa_kg=6500, tem_mtr=False, construtora="B",
                 recebida_em=HOJE - timedelta(days=9), **base),
          Viagem(status="retirada", volume_m3=4, massa_kg=None, tem_mtr=False, construtora="A", **base)]
    r = calcular_destino(vs, HOJE)
    t = r["totais"]
    assert t["cargas"] == 2 and t["toneladas"] == 11.7 and t["densidade"] == 1.3
    assert t["divergencias"] == 1 and t["cdf_pendente"] == 1 and t["a_caminho"] == 1
    assert [o["nome"] for o in r["por_origem"]] == ["B", "A"] and r["semanas"][-2]["valor"] == 5.2   # sábado, dia 14
