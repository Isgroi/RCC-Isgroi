"""Painéis: cada empresa vê os números da parte dela (construtora, locadora, destino)."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dominio.documentos import mtr_exigido
from ..dominio.indicadores import Viagem, calcular, calcular_destino, calcular_locadora
from ..dominio.ordens import comprovada
from ..models import Cacamba, Obra, Ordem, Usuario, agora
from .ordens import CARREGAR_JUNTO
from .cadastros import CATEGORIA
from .deps import usuario_atual

router = APIRouter(prefix="/api/painel", tags=["painel"])
PERIODO = Query(90, ge=7, le=730)


def _quando(o: Ordem, tipo: str):
    ev = next((e for e in o.eventos if e.tipo == tipo), None)
    return ev.quando if ev else None


def _viagem(o: Ordem) -> Viagem:
    exige = mtr_exigido(o.classe, o.obra.grande_gerador)
    return Viagem(
        obra_id=o.obra_id, status=o.status, classe=o.classe, volume_m3=o.volume_m3, massa_kg=o.massa_kg,
        destino=o.destinador.nome if o.destinador else None,
        destino_tipo=CATEGORIA.get(o.destinador.categoria or "") if o.destinador else None,
        instalada_em=o.instalada_em or _quando(o, "instalada"), retirada_em=_quando(o, "retirada"),
        tem_ctr=bool(o.ctr_numero), mtr_exigido=exige, tem_mtr=bool(o.mtr_numero),
        comprovada=comprovada(o.status, o.ctr_numero, exige, o.mtr_numero),
        construtora=o.obra.construtora.nome, cacamba=o.cacamba.codigo if o.cacamba else None,
        motorista=o.motorista.nome if o.motorista else None, recebida_em=_quando(o, "recebida"),
        tem_cdf=bool(o.cdf_numero), divergencia=bool(o.divergencia))


def _exigir(u: Usuario, tipo: str, nome: str) -> None:
    if u.empresa.tipo != tipo or u.papel == "motorista":
        raise HTTPException(403, f"Este painel é {nome}.")


@router.get("/construtora")
def painel_construtora(dias: int = PERIODO, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    _exigir(u, "construtora", "das construtoras")
    obras = list(db.scalars(select(Obra).where(Obra.construtora_id == u.empresa_id).order_by(Obra.nome)))
    ordens = db.scalars(select(Ordem).join(Obra).options(*CARREGAR_JUNTO)
                        .where(Obra.construtora_id == u.empresa_id, Ordem.status != "cancelada")).unique()
    r = calcular([_viagem(o) for o in ordens], agora(), dias=dias)
    vazio = {"viagens": 0, "m3": 0.0, "por_classe": {c: 0.0 for c in "ABCD"}, "sem_ctr": 0, "sem_mtr": 0, "na_obra_agora": 0}
    r["por_obra"] = [{"id": ob.id, "nome": ob.nome, "bairro": ob.bairro, "grande_gerador": ob.grande_gerador,
                      **r["por_obra"].get(ob.id, vazio)} for ob in obras]
    r["empresa"] = r["construtora"] = u.empresa.nome
    return r


@router.get("/locadora")
def painel_locadora(dias: int = PERIODO, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    _exigir(u, "transportadora", "das locadoras")
    cacambas = [c.codigo for c in db.scalars(select(Cacamba).where(Cacamba.transportadora_id == u.empresa_id,
                                                                    Cacamba.ativa.is_(True)).order_by(Cacamba.codigo))]
    ordens = db.scalars(select(Ordem).options(*CARREGAR_JUNTO)
                        .where(Ordem.transportadora_id == u.empresa_id, Ordem.status != "cancelada")).unique()
    r = calcular_locadora([_viagem(o) for o in ordens], cacambas, agora(), dias=dias)
    r["empresa"] = u.empresa.nome
    return r


@router.get("/destino")
def painel_destino(dias: int = PERIODO, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    _exigir(u, "destinador", "dos destinos")
    ordens = db.scalars(select(Ordem).options(*CARREGAR_JUNTO)
                        .where(Ordem.destinador_id == u.empresa_id, Ordem.status != "cancelada")).unique()
    r = calcular_destino([_viagem(o) for o in ordens], agora(), dias=dias)
    r["empresa"] = u.empresa.nome
    return r
