
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import PRAZO_PADRAO_DIAS
from ..database import get_db
from ..dominio.ordens import ATIVOS, dias_na_obra, situacao_cacamba
from ..models import Cacamba, Empresa, Motorista, Obra, Ordem, agora
from ..dominio.documentos import mtr_exigido
from ..dominio.ordens import comprovada
from .deps import empresa_atual, exigir_gestor, usuario_atual
from ..models import Usuario
from ..dominio.validacoes import padroes_publicos

router = APIRouter(prefix="/api", tags=["cadastros"])


CATEGORIA = {"att": "Área de Transbordo e Triagem", "usina": "Usina de reciclagem", "aterro_inertes": "Aterro de inertes"}


def empresa_out(e: Empresa) -> dict:
    return {"id": e.id, "nome": e.nome, "tipo": e.tipo, "municipio": e.municipio,
            "categoria": e.categoria, "categoria_nome": CATEGORIA.get(e.categoria or "")}


@router.get("/rede")
def rede(u: Usuario = Depends(usuario_atual)):
    """Endereços deste computador na rede local, para abrir o app do motorista no celular."""
    import socket
    ips: set[str] = set()
    principal = ""
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith("127.") and not ip.startswith("169.254."):
                ips.add(ip)
    except OSError:
        pass
    try:  # o endereço que o computador usaria para sair para a rede (não envia nada)
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        if not ip.startswith("127."):
            ips.add(ip)
            principal = ip
    except OSError:
        pass
    privados = [ip for ip in ips if ip.startswith(("192.168.", "10.")) or
                (ip.startswith("172.") and 16 <= int(ip.split(".")[1]) <= 31)]
    lista = sorted(privados or ips)
    # O endereço usado para sair para a rede (o do Wi-Fi) vem primeiro; os outros costumam
    # ser placas virtuais (WSL, VirtualBox) que o celular não alcança.
    if principal in lista:
        lista.remove(principal)
        lista.insert(0, principal)
    return {"enderecos": lista}


@router.get("/padroes")
def padroes():
    """Formatos aceitos para CTR, MTR, CDF e placa (mostrados como exemplo nas telas)."""
    return padroes_publicos()


@router.get("/empresas")
def listar_empresas(tipo: str | None = None, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    """Empresas com quem se pode trabalhar (nome, tipo e categoria). Sem dados internos."""
    q = select(Empresa).order_by(Empresa.tipo, Empresa.nome)
    if tipo:
        q = q.where(Empresa.tipo == tipo)
    return [empresa_out(e) for e in db.scalars(q)]


@router.get("/obras")
def listar_obras(eu: Empresa = Depends(empresa_atual), db: Session = Depends(get_db)):
    if eu.tipo != "construtora":
        raise HTTPException(403, "Só a construtora vê a lista de obras dela.")
    obras = db.scalars(select(Obra).where(Obra.construtora_id == eu.id).order_by(Obra.nome))
    return [{"id": o.id, "nome": o.nome, "endereco": o.endereco, "bairro": o.bairro,
             "municipio": o.municipio, "grande_gerador": o.grande_gerador} for o in obras]


@router.get("/cacambas")
def listar_cacambas(u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    exigir_gestor(u)
    eu = u.empresa
    if eu.tipo != "transportadora":
        raise HTTPException(403, "Só a empresa de caçambas vê o pátio.")
    cs = db.scalars(select(Cacamba).where(Cacamba.transportadora_id == eu.id).order_by(Cacamba.codigo))
    return [cacamba_out(db, c) for c in cs]


def cacamba_out(db: Session, c: Cacamba) -> dict:
    ativa = db.scalar(select(Ordem).where(Ordem.cacamba_id == c.id, Ordem.status.in_([s.value for s in ATIVOS])))
    dias = dias_na_obra(ativa.instalada_em, agora()) if ativa and ativa.status == "instalada" else 0
    sit = situacao_cacamba(c.em_manutencao, ativa.status if ativa else None, dias, PRAZO_PADRAO_DIAS)
    return {"id": c.id, "codigo": c.codigo, "capacidade_m3": c.capacidade_m3, "em_manutencao": c.em_manutencao,
            "ativa": c.ativa, "situacao": sit if c.ativa else "inativa",
            "ordem_id": ativa.id if ativa else None, "ordem": ativa.codigo if ativa else None,
            "obra": ativa.obra.nome if ativa else None, "bairro": ativa.obra.bairro if ativa else None,
            "dias_na_obra": dias}


def _minha_cacamba(db: Session, cacamba_id: int, eu: Empresa) -> Cacamba:
    c = db.get(Cacamba, cacamba_id)
    if not c or c.transportadora_id != eu.id:
        raise HTTPException(404, "Caçamba não encontrada.")
    return c


@router.get("/cacambas/{cacamba_id}")
def detalhar_cacamba(cacamba_id: int, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    exigir_gestor(u)
    eu = u.empresa
    """Caçamba com o histórico de todas as viagens que já fez."""
    c = _minha_cacamba(db, cacamba_id, eu)
    viagens = db.scalars(select(Ordem).where(Ordem.cacamba_id == c.id).order_by(Ordem.id.desc()))
    return {**cacamba_out(db, c), "viagens": [
        {"id": o.id, "codigo": o.codigo, "status": o.status, "obra": o.obra.nome,
         "destino": o.destinador.nome if o.destinador else None, "criado_em": o.criado_em.isoformat(),
         "comprovada": comprovada(o.status, o.ctr_numero, mtr_exigido(o.classe, o.obra.grande_gerador), o.mtr_numero)}
        for o in viagens]}


@router.post("/cacambas/{cacamba_id}/manutencao")
def alternar_manutencao(cacamba_id: int, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    exigir_gestor(u)
    eu = u.empresa
    c = _minha_cacamba(db, cacamba_id, eu)
    if cacamba_out(db, c)["ordem_id"]:
        raise HTTPException(400, f"A caçamba {c.codigo} está em uso. Ela só vai para manutenção quando voltar ao pátio.")
    c.em_manutencao = not c.em_manutencao
    db.commit()
    return cacamba_out(db, c)


@router.get("/obras/{obra_id}/relatorio")
def relatorio_obra(obra_id: int, eu: Empresa = Depends(empresa_atual), db: Session = Depends(get_db)):
    """Relatório de resíduos da obra: volumes, pesos, destinos e documentos pendentes."""
    from .ordens import ordem_out  # evita import circular
    obra = db.get(Obra, obra_id)
    if not obra or obra.construtora_id != eu.id:
        raise HTTPException(404, "Obra não encontrada.")
    ordens = list(db.scalars(select(Ordem).where(Ordem.obra_id == obra.id, Ordem.status != "cancelada").order_by(Ordem.id)))
    lista = [ordem_out(o) for o in ordens]
    saiu = [o for o in lista if o["status"] in ("retirada", "recebida")]
    return {
        "obra": {"id": obra.id, "nome": obra.nome, "endereco": obra.endereco, "bairro": obra.bairro,
                 "municipio": obra.municipio, "grande_gerador": obra.grande_gerador, "construtora": eu.nome},
        "totais": {
            "retiradas": len(saiu),
            "volume_m3": sum(o["volume_m3"] or 0 for o in saiu),
            "massa_kg": sum(o["massa_kg"] or 0 for o in saiu),   # só o que foi pesado
            "comprovadas": sum(1 for o in lista if o["comprovada"]),
            "ctr_pendente": sum(1 for o in saiu if not o["ctr_numero"]),
            "mtr_pendente": sum(1 for o in lista if o["mtr_exigido"] and not o["mtr_numero"] and o["status"] != "solicitado"),
            "em_andamento": len(lista) - len(saiu),
        },
        "ordens": lista,
    }


@router.get("/motoristas")
def listar_motoristas(u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    exigir_gestor(u)
    eu = u.empresa
    if eu.tipo != "transportadora":
        raise HTTPException(403, "Só a empresa de caçambas vê os motoristas.")
    q = select(Motorista).where(Motorista.transportadora_id == eu.id, Motorista.ativo.is_(True)).order_by(Motorista.nome)
    return [{"id": m.id, "nome": m.nome, "placa": m.placa} for m in db.scalars(q)]
