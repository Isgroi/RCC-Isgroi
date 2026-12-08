"""Indicadores do painel da construtora: quanto resíduo saiu, de onde, para onde e com que papéis.

Funções puras: recebem um resumo de cada viagem e devolvem os números. Assim dá para testar sem
banco e conferir as contas na mão.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta

CLASSES = "ABCD"


@dataclass(frozen=True)
class Viagem:
    obra_id: int
    status: str
    classe: str
    volume_m3: float | None
    massa_kg: float | None
    destino: str | None
    destino_tipo: str | None
    instalada_em: datetime | None
    retirada_em: datetime | None
    tem_ctr: bool
    mtr_exigido: bool
    tem_mtr: bool
    comprovada: bool
    # Usados nos painéis da locadora e do destino.
    construtora: str = ""
    cacamba: str | None = None
    motorista: str | None = None
    recebida_em: datetime | None = None
    tem_cdf: bool = False
    divergencia: bool = False


def _saiu(v: Viagem) -> bool:
    return v.status in ("retirada", "recebida")


def calcular(viagens: list[Viagem], hoje: datetime, dias: int = 90, semanas: int = 10) -> dict:
    """Números do período (últimos `dias`) e a série semanal das últimas `semanas`."""
    inicio = hoje - timedelta(days=dias)
    no_periodo = [v for v in viagens if _saiu(v) and v.retirada_em and v.retirada_em >= inicio]
    recebidas = [v for v in no_periodo if v.status == "recebida"]
    m3 = sum(v.volume_m3 or 0 for v in no_periodo)
    estadias = [(v.retirada_em - v.instalada_em).total_seconds() / 86400
                for v in no_periodo if v.instalada_em and v.retirada_em and v.retirada_em >= v.instalada_em]

    por_obra: dict[int, dict] = defaultdict(lambda: {"viagens": 0, "m3": 0.0, "por_classe": {c: 0.0 for c in CLASSES},
                                                     "sem_ctr": 0, "sem_mtr": 0, "na_obra_agora": 0})
    for v in viagens:
        if v.status == "instalada":
            por_obra[v.obra_id]["na_obra_agora"] += 1
        if _saiu(v) and not v.tem_ctr:
            por_obra[v.obra_id]["sem_ctr"] += 1
        if v.mtr_exigido and not v.tem_mtr and v.status in ("aceito", "instalada", "retirada", "recebida"):
            por_obra[v.obra_id]["sem_mtr"] += 1
    for v in no_periodo:
        o = por_obra[v.obra_id]
        o["viagens"] += 1
        o["m3"] += v.volume_m3 or 0
        o["por_classe"][v.classe] = o["por_classe"].get(v.classe, 0) + (v.volume_m3 or 0)

    por_classe = {c: sum(v.volume_m3 or 0 for v in no_periodo if v.classe == c) for c in CLASSES}
    destinos: dict[str, dict] = {}
    for v in no_periodo:
        d = destinos.setdefault(v.destino or "Sem destino", {"nome": v.destino or "Sem destino",
                                                              "tipo": v.destino_tipo, "m3": 0.0, "viagens": 0})
        d["m3"] += v.volume_m3 or 0
        d["viagens"] += 1

    # Semanas de segunda a domingo, a mais antiga primeiro.
    segunda = (hoje - timedelta(days=hoje.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    serie = []
    for i in range(semanas - 1, -1, -1):
        ini = segunda - timedelta(weeks=i)
        fim = ini + timedelta(weeks=1)
        da_semana = [v for v in viagens if _saiu(v) and v.retirada_em and ini <= v.retirada_em < fim]
        serie.append({"inicio": ini.date().isoformat(), "m3": round(sum(v.volume_m3 or 0 for v in da_semana), 1),
                      "viagens": len(da_semana)})

    return {
        "periodo_dias": dias,
        "totais": {
            "viagens": len(no_periodo),
            "m3": round(m3, 1),
            "toneladas": round(sum(v.massa_kg or 0 for v in no_periodo) / 1000, 1),
            "comprovadas": sum(1 for v in recebidas if v.comprovada),
            "recebidas": len(recebidas),
            "comprovadas_pct": round(100 * sum(1 for v in recebidas if v.comprovada) / len(recebidas)) if recebidas else None,
            "dias_medios_na_obra": round(sum(estadias) / len(estadias), 1) if estadias else None,
            "reaproveitavel_pct": round(100 * por_classe["A"] / m3) if m3 else None,  # Classe A volta como agregado
        },
        "por_obra": dict(por_obra),
        "por_classe": {c: round(x, 1) for c, x in por_classe.items()},
        "por_destino": sorted(destinos.values(), key=lambda d: -d["m3"]),
        "semanas": serie,
    }


def _serie(viagens: list[Viagem], hoje: datetime, semanas: int, quando, valor) -> list[dict]:
    segunda = (hoje - timedelta(days=hoje.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    serie = []
    for i in range(semanas - 1, -1, -1):
        ini = segunda - timedelta(weeks=i)
        fim = ini + timedelta(weeks=1)
        da_semana = [v for v in viagens if quando(v) and ini <= quando(v) < fim]
        serie.append({"inicio": ini.date().isoformat(), "valor": round(sum(valor(v) for v in da_semana), 1),
                      "viagens": len(da_semana)})
    return serie


def _dias_dentro(ini: datetime | None, fim: datetime | None, de: datetime, ate: datetime) -> float:
    """Quantos dias do intervalo [ini, fim] caem dentro de [de, ate]."""
    if ini is None:
        return 0.0
    a, b = max(ini, de), min(fim or ate, ate)
    return max(0.0, (b - a).total_seconds() / 86400)


def calcular_locadora(viagens: list[Viagem], cacambas: list[str], hoje: datetime, dias: int = 90,
                      semanas: int = 10, parada_dias: int = 15) -> dict:
    """Frota, giro e documentos da locadora.

    Ocupação = dias que cada caçamba passou em obra no período / (caçambas × dias do período).
    Caçamba parada = está livre e não sai para uma obra há mais de `parada_dias` dias.
    """
    inicio = hoje - timedelta(days=dias)
    feitas = [v for v in viagens if _saiu(v) and v.retirada_em and v.retirada_em >= inicio]
    em_obra = {c: 0.0 for c in cacambas}
    ultima_saida: dict[str, datetime] = {}
    for v in viagens:
        if not v.cacamba or v.status in ("solicitado", "cancelada"):
            continue
        if v.cacamba in em_obra and v.status in ("instalada", "retirada", "recebida"):
            em_obra[v.cacamba] += _dias_dentro(v.instalada_em, v.retirada_em, inicio, hoje)
        marco = v.retirada_em or v.instalada_em
        if marco and (v.cacamba not in ultima_saida or marco > ultima_saida[v.cacamba]):
            ultima_saida[v.cacamba] = marco
    ocupadas_agora = {v.cacamba for v in viagens if v.status in ("aceito", "instalada")}
    ocupacao = round(100 * sum(em_obra.values()) / (len(cacambas) * dias)) if cacambas else None
    estadias = [(v.retirada_em - v.instalada_em).total_seconds() / 86400
                for v in feitas if v.instalada_em and v.retirada_em >= v.instalada_em]
    recebidas = [v for v in feitas if v.status == "recebida"]

    por_cacamba = []
    for c in cacambas:
        ult = ultima_saida.get(c)
        parada = None if c in ocupadas_agora else (round((hoje - ult).total_seconds() / 86400) if ult else None)
        por_cacamba.append({"codigo": c, "viagens": sum(1 for v in feitas if v.cacamba == c),
                            "ocupacao_pct": round(100 * em_obra[c] / dias), "em_uso": c in ocupadas_agora,
                            "parada_dias": parada, "parada": parada is not None and parada > parada_dias})
    motoristas: dict[str, int] = defaultdict(int)
    clientes: dict[str, dict] = {}
    for v in feitas:
        if v.motorista:
            motoristas[v.motorista] += 1
        cl = clientes.setdefault(v.construtora, {"nome": v.construtora, "viagens": 0, "m3": 0.0})
        cl["viagens"] += 1
        cl["m3"] += v.volume_m3 or 0
    return {
        "periodo_dias": dias,
        "totais": {
            "viagens": len(feitas),
            "m3": round(sum(v.volume_m3 or 0 for v in feitas), 1),
            "ocupacao_pct": ocupacao,
            "dias_medios_na_obra": round(sum(estadias) / len(estadias), 1) if estadias else None,
            "ctr_em_dia_pct": round(100 * sum(1 for v in feitas if v.tem_ctr) / len(feitas)) if feitas else None,
            "sem_ctr": sum(1 for v in viagens if _saiu(v) and not v.tem_ctr),
            "frota": len(cacambas), "em_uso": len(ocupadas_agora & set(cacambas)),
            "paradas": sum(1 for c in por_cacamba if c["parada"]),
            "recebidas": len(recebidas),
        },
        "por_cacamba": sorted(por_cacamba, key=lambda c: (-c["ocupacao_pct"], c["codigo"])),
        "por_motorista": sorted(({"nome": n, "viagens": q} for n, q in motoristas.items()), key=lambda m: -m["viagens"]),
        "por_cliente": sorted(clientes.values(), key=lambda c: -c["m3"]),
        "semanas": _serie(viagens, hoje, semanas, lambda v: v.retirada_em if _saiu(v) else None, lambda v: 1),
    }


def calcular_destino(viagens: list[Viagem], hoje: datetime, dias: int = 90, semanas: int = 10) -> dict:
    """Cargas recebidas, toneladas, origens e CDF pendente do destino."""
    inicio = hoje - timedelta(days=dias)
    rec = [v for v in viagens if v.status == "recebida" and v.recebida_em and v.recebida_em >= inicio]
    t = sum(v.massa_kg or 0 for v in rec) / 1000
    m3 = sum(v.volume_m3 or 0 for v in rec if v.massa_kg)
    origens: dict[str, dict] = {}
    for v in rec:
        o = origens.setdefault(v.construtora, {"nome": v.construtora, "cargas": 0, "toneladas": 0.0})
        o["cargas"] += 1
        o["toneladas"] += (v.massa_kg or 0) / 1000
    for o in origens.values():
        o["toneladas"] = round(o["toneladas"], 1)
    return {
        "periodo_dias": dias,
        "totais": {
            "cargas": len(rec),
            "toneladas": round(t, 1),
            "m3": round(sum(v.volume_m3 or 0 for v in rec), 1),
            "densidade": round(t / m3, 2) if m3 else None,   # t/m³; entulho fica perto de 1,2 a 1,5
            "divergencias": sum(1 for v in rec if v.divergencia),
            "cdf_pendente": sum(1 for v in viagens if v.status == "recebida" and (v.tem_mtr or v.mtr_exigido) and not v.tem_cdf),
            "a_caminho": sum(1 for v in viagens if v.status == "retirada"),
        },
        "por_classe": {c: round(sum((v.massa_kg or 0) for v in rec if v.classe == c) / 1000, 1) for c in CLASSES},
        "por_origem": sorted(origens.values(), key=lambda o: -o["toneladas"]),
        "semanas": _serie(rec, hoje, semanas, lambda v: v.recebida_em, lambda v: (v.massa_kg or 0) / 1000),
    }
