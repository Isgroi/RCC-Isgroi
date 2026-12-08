"""Ordens de serviço: o caminho da caçamba do pedido até o destino."""
import secrets
from dataclasses import asdict

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from .. import config
from ..database import get_db
from ..dominio.arquivos import MIME, validar_anexo
from ..dominio.documentos import avaliar_documentos, mtr_exigido
from ..dominio.mtr import CODIGO_IBAMA_POR_CLASSE, DadosMTR, criar_emissor, pode_emitir_mtr
from ..dominio.ordens import (ATIVOS, RegraViolada, comprovada, dias_na_obra, proximo_status,
                              validar_pedido, validar_recebimento, validar_retirada)
from ..dominio.auditoria import chave_documento, conferir
from ..dominio.validacoes import validar_massa, validar_padrao
from ..models import Arquivo, Cacamba, Empresa, Evento, Motorista, Obra, Ordem, Usuario, agora, dados_evento
from ..schemas import Aceite, AnexoCTR, Instalacao, NovoPedido, Recebimento, Retirada
from .deps import exigir_gestor, participa, usuario_atual

router = APIRouter(prefix="/api/ordens", tags=["ordens"])
arquivos_router = APIRouter(prefix="/api/arquivos", tags=["arquivos"])


def _erro(e: RegraViolada) -> HTTPException:
    return HTTPException(403 if str(e).startswith("Só a") else 400, str(e))


def ordem_out(o: Ordem) -> dict:
    exige = mtr_exigido(o.classe, o.obra.grande_gerador)
    return {
        "id": o.id, "codigo": o.codigo, "status": o.status,
        "obra": {"id": o.obra.id, "nome": o.obra.nome, "endereco": o.obra.endereco,
                 "bairro": o.obra.bairro, "municipio": o.obra.municipio, "grande_gerador": o.obra.grande_gerador},
        "transportadora_id": o.transportadora_id, "destinador_id": o.destinador_id,
        "construtora": o.obra.construtora.nome,
        "transportadora": o.transportadora.nome,
        "destinador": o.destinador.nome if o.destinador else None,
        "destinador_categoria": o.destinador.categoria if o.destinador else None,
        "classe": o.classe, "capacidade_m3": o.capacidade_m3,
        "cacamba": o.cacamba.codigo if o.cacamba else None, "cacamba_id": o.cacamba_id,
        "motorista": {"id": o.motorista.id, "nome": o.motorista.nome, "placa": o.motorista.placa} if o.motorista else None,
        "volume_m3": o.volume_m3, "massa_kg": o.massa_kg,
        "ctr_numero": o.ctr_numero, "mtr_numero": o.mtr_numero, "mtr_modo": o.mtr_modo, "cdf_numero": o.cdf_numero,
        "mtr_exigido": exige, "divergencia": o.divergencia,
        "dias_na_obra": dias_na_obra(o.instalada_em, agora()) if o.status == "instalada" else 0,
        "comprovada": comprovada(o.status, o.ctr_numero, exige, o.mtr_numero),
        "criado_em": o.criado_em.isoformat(),
        "instalada_em": o.instalada_em.isoformat() if o.instalada_em else None,
        "atualizado_em": (o.eventos[-1].quando if o.eventos else o.criado_em).isoformat(),
        "eventos": [{"tipo": e.tipo, "autor": e.autor, "detalhe": e.detalhe, "quando": e.quando.isoformat()}
                    for e in o.eventos],
    }


# Carrega junto tudo que ordem_out usa: uma consulta por tipo de dado em vez de várias por ordem.
CARREGAR_JUNTO = (selectinload(Ordem.eventos), joinedload(Ordem.obra).joinedload(Obra.construtora),
                  joinedload(Ordem.transportadora), joinedload(Ordem.destinador),
                  joinedload(Ordem.cacamba), joinedload(Ordem.motorista))


def _autor(u: Usuario) -> str:
    return f"{u.nome} ({u.empresa.nome})"


def _registrar(o: Ordem, u: Usuario, tipo: str, detalhe: str = "") -> None:
    o.eventos.append(Evento(tipo=tipo, autor_empresa_id=u.empresa_id, autor=_autor(u), detalhe=detalhe))


def _buscar(db: Session, ordem_id: int, u: Usuario) -> Ordem:
    o = db.get(Ordem, ordem_id)
    # 404 também quando não participa: assim ninguém descobre que a ordem existe.
    if not o or not participa(o, u):
        raise HTTPException(404, "Ordem não encontrada.")
    return o


def _avancar(o: Ordem, acao: str, u: Usuario) -> None:
    try:
        o.status = proximo_status(o.status, acao, u.empresa.tipo).value
    except RegraViolada as e:
        raise _erro(e)


@router.get("")
def listar(u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    q = select(Ordem).join(Obra).options(*CARREGAR_JUNTO).order_by(Ordem.id.desc())
    if u.papel == "motorista":
        q = q.where(Ordem.motorista_id == u.motorista_id)
    else:
        q = q.where(or_(Obra.construtora_id == u.empresa_id, Ordem.transportadora_id == u.empresa_id,
                        Ordem.destinador_id == u.empresa_id))
    return [ordem_out(o) for o in db.scalars(q).unique()]


@router.get("/{ordem_id}")
def detalhar(ordem_id: int, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    o = _buscar(db, ordem_id, u)
    return {**ordem_out(o), "historico": conferir_historico(o)}


def conferir_historico(o: Ordem) -> dict:
    """Confere o lacre de todos os eventos da ordem (ver dominio/auditoria.py)."""
    falha = conferir(config.SEGREDO_AUDITORIA, [(dados_evento(e), e.lacre) for e in o.eventos])
    if falha is None:
        return {"integro": True, "mensagem": "Histórico íntegro: nenhum passo foi alterado fora do sistema."}
    return {"integro": False, "evento": falha,
            "mensagem": f"Atenção: o histórico foi alterado fora do sistema a partir do passo {falha + 1}."}


@router.get("/{ordem_id}/historico")
def historico(ordem_id: int, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    return conferir_historico(_buscar(db, ordem_id, u))


@router.post("", status_code=201)
def criar(dados: NovoPedido, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    if u.empresa.tipo != "construtora":
        raise HTTPException(403, "Só a construtora faz pedido de caçamba.")
    obra = db.get(Obra, dados.obra_id)
    if not obra or obra.construtora_id != u.empresa_id:
        raise HTTPException(404, "Obra não encontrada.")
    transp = db.get(Empresa, dados.transportadora_id)
    if not transp or transp.tipo != "transportadora":
        raise HTTPException(400, "Escolha uma empresa de caçambas válida.")
    try:
        validar_pedido(dados.classe, dados.capacidade_m3)
    except RegraViolada as e:
        raise _erro(e)
    o = Ordem(obra=obra, transportadora=transp, classe=dados.classe, capacidade_m3=dados.capacidade_m3,
              status="solicitado", criado_em=agora())
    db.add(o)
    _registrar(o, u, "solicitado", f"Caçamba de {dados.capacidade_m3:g} m³, Classe {dados.classe}")
    db.commit()
    return ordem_out(o)


@router.post("/{ordem_id}/aceitar")
def aceitar(ordem_id: int, dados: Aceite, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    exigir_gestor(u)
    o = _buscar(db, ordem_id, u)
    cac, mot = db.get(Cacamba, dados.cacamba_id), db.get(Motorista, dados.motorista_id)
    if not cac or cac.transportadora_id != u.empresa_id or not mot or mot.transportadora_id != u.empresa_id:
        raise HTTPException(400, "Caçamba ou motorista não pertencem à sua empresa.")
    if not cac.ativa or not mot.ativo:
        raise HTTPException(400, "Essa caçamba ou esse motorista foi desativado.")
    ocupada = db.scalar(select(Ordem).where(Ordem.cacamba_id == cac.id, Ordem.status.in_([s.value for s in ATIVOS])))
    if ocupada or cac.em_manutencao:
        raise HTTPException(400, f"A caçamba {cac.codigo} não está livre no pátio.")
    _avancar(o, "aceitar", u)
    o.cacamba, o.motorista = cac, mot
    _registrar(o, u, "aceito", f"Caçamba {cac.codigo} com {mot.nome} ({mot.placa})")
    db.commit()
    return ordem_out(o)


@router.post("/{ordem_id}/instalar")
def instalar(ordem_id: int, dados: Instalacao, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    o = _buscar(db, ordem_id, u)
    _avancar(o, "instalar", u)
    o.instalada_em = agora()
    _registrar(o, u, "instalada", dados.observacao.strip())
    db.commit()
    return ordem_out(o)


@router.post("/{ordem_id}/retirar")
def retirar(ordem_id: int, dados: Retirada, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    o = _buscar(db, ordem_id, u)
    dest = db.get(Empresa, dados.destinador_id)
    if not dest or dest.tipo != "destinador":
        raise HTTPException(400, "Escolha um destino válido (ATT, usina ou aterro de inertes).")
    try:
        validar_retirada(dados.volume_m3, dados.classe, o.capacidade_m3)
        ctr = validar_padrao("ctr", dados.ctr_numero) if dados.ctr_numero.strip() else None
    except RegraViolada as e:
        raise _erro(e)
    if ctr:
        _numero_livre(db, o, "ctr_chave", ctr, "CTR", u)
    _avancar(o, "retirar", u)
    o.volume_m3, o.classe, o.destinador, o.ctr_numero = dados.volume_m3, dados.classe, dest, ctr
    _registrar(o, u, "retirada", f"{dados.volume_m3:g} m³, Classe {dados.classe}, para {dest.nome}"
               + ("" if ctr else ", sem CTR"))
    db.commit()
    return ordem_out(o)


@router.post("/{ordem_id}/receber")
def receber(ordem_id: int, dados: Recebimento, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    exigir_gestor(u)
    o = _buscar(db, ordem_id, u)
    try:
        validar_recebimento(dados.massa_kg)
        validar_massa(dados.massa_kg)
    except RegraViolada as e:
        raise _erro(e)
    _avancar(o, "receber", u)
    o.massa_kg = dados.massa_kg
    o.divergencia = dados.divergencia.strip() or None
    _registrar(o, u, "recebida", ". ".join(x for x in [
        dados.massa_kg and f"Pesagem de {dados.massa_kg:g} kg", o.divergencia and "Divergência registrada"] if x))
    db.commit()
    return ordem_out(o)


@router.post("/{ordem_id}/cancelar")
def cancelar(ordem_id: int, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    exigir_gestor(u)
    o = _buscar(db, ordem_id, u)
    _avancar(o, "cancelar", u)
    _registrar(o, u, "cancelada")
    db.commit()
    return ordem_out(o)


def _pode_trocar(atual: str | None, novo: str, corrigir: bool, sigla: str, u: Usuario,
                 motivo: str = "") -> str | None:
    """Número de documento oficial não muda em silêncio: só com 'corrigir', por quem gerencia
    e explicando o motivo, que fica no histórico."""
    if not atual:
        return None
    if chave_documento(atual) == chave_documento(novo):
        raise HTTPException(400, f"Esse {sigla} já está registrado nesta viagem.")
    if not corrigir:
        raise HTTPException(400, f"Esta viagem já tem o {sigla} {atual}. Para trocar, marque que é uma correção.")
    exigir_gestor(u)
    if len(motivo.strip()) < 10:
        raise HTTPException(400, f"Explique o motivo da correção do {sigla} (pelo menos 10 letras). Ele fica no histórico.")
    return atual


def _numero_livre(db: Session, o: Ordem, campo: str, numero: str, sigla: str, u: Usuario) -> None:
    """O mesmo CTR ou MTR não pode valer para duas viagens, nem escrito de outro jeito."""
    chave = chave_documento(numero)
    outra = db.scalar(select(Ordem).where(getattr(Ordem, campo) == chave, Ordem.id != o.id))
    if outra is None:
        return
    onde = f" (na {outra.codigo})" if participa(outra, u) else ""
    raise HTTPException(409, f"Este {sigla} já foi usado em outra viagem{onde}. Cada viagem tem o seu {sigla}.")


def _cdf_compativel(db: Session, o: Ordem, numero: str) -> None:
    """Um CDF pode cobrir várias viagens, mas só do mesmo gerador para o mesmo destino."""
    chave = chave_documento(numero)
    for outra in db.scalars(select(Ordem).where(Ordem.cdf_chave == chave, Ordem.id != o.id)):
        if outra.destinador_id != o.destinador_id or outra.obra.construtora_id != o.obra.construtora_id:
            raise HTTPException(409, "Este CDF já foi usado para outro gerador ou outro destino. "
                                     "Um CDF só junta viagens da mesma construtora para o mesmo destino.")


@router.post("/{ordem_id}/ctr")
def anexar_ctr(ordem_id: int, dados: AnexoCTR, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    o = _buscar(db, ordem_id, u)
    if u.empresa.tipo != "transportadora":
        raise HTTPException(403, "O CTR é emitido pela transportadora.")
    if o.status not in ("retirada", "recebida"):
        raise HTTPException(400, "O CTR é anexado a partir da retirada.")
    try:
        novo = validar_padrao("ctr", dados.numero)
    except RegraViolada as e:
        raise _erro(e)
    anterior = _pode_trocar(o.ctr_numero, novo, dados.corrigir, "CTR", u, dados.motivo)
    _numero_livre(db, o, "ctr_chave", novo, "CTR", u)
    o.ctr_numero = novo
    _registrar(o, u, "ctr_corrigido" if anterior else "ctr_anexado",
               f"{anterior} -> {novo}. Motivo: {dados.motivo.strip()}" if anterior else novo)
    db.commit()
    return ordem_out(o)


@router.post("/{ordem_id}/cdf")
def registrar_cdf(ordem_id: int, dados: AnexoCTR, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    exigir_gestor(u)
    o = _buscar(db, ordem_id, u)
    if u.empresa.tipo != "destinador":
        raise HTTPException(403, "O CDF é emitido pelo destino.")
    if o.status != "recebida":
        raise HTTPException(400, "O CDF só é emitido depois do recebimento.")
    if not (o.mtr_numero or mtr_exigido(o.classe, o.obra.grande_gerador)):
        raise HTTPException(400, "Esta viagem não tem MTR, então não precisa de CDF.")
    try:
        novo = validar_padrao("cdf", dados.numero)
    except RegraViolada as e:
        raise _erro(e)
    anterior = _pode_trocar(o.cdf_numero, novo, dados.corrigir, "CDF", u, dados.motivo)
    _cdf_compativel(db, o, novo)
    o.cdf_numero = novo
    _registrar(o, u, "cdf_corrigido" if anterior else "cdf_registrado",
               f"{anterior} -> {novo}. Motivo: {dados.motivo.strip()}" if anterior else novo)
    db.commit()
    return ordem_out(o)


@router.get("/{ordem_id}/documentos")
def documentos(ordem_id: int, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    o = _buscar(db, ordem_id, u)
    return avaliar_documentos(o.classe, o.obra.grande_gerador, o.obra.municipio)


def _dados_mtr(o: Ordem) -> DadosMTR:
    dest = o.destinador
    return DadosMTR(
        gerador_nome=o.obra.construtora.nome, gerador_cnpj=o.obra.construtora.cnpj,
        obra_endereco=f"{o.obra.endereco}, {o.obra.bairro}, {o.obra.municipio}",
        transportador_nome=o.transportadora.nome, transportador_cnpj=o.transportadora.cnpj,
        motorista=o.motorista.nome if o.motorista else "", placa=o.motorista.placa if o.motorista else "",
        destinador_nome=dest.nome if dest else "A definir", destinador_cnpj=dest.cnpj if dest else "",
        residuo_codigo=CODIGO_IBAMA_POR_CLASSE[o.classe], classe=o.classe,
        quantidade=o.volume_m3 or o.capacidade_m3)


@router.get("/{ordem_id}/mtr")
def ver_mtr(ordem_id: int, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    o = _buscar(db, ordem_id, u)
    if not o.mtr_numero:
        raise HTTPException(404, "Esta ordem ainda não tem MTR.")
    ev = next((e for e in reversed(o.eventos) if e.tipo == "mtr_gerado"), None)
    return {"numero": o.mtr_numero, "modo": o.mtr_modo, "valido": o.mtr_modo != "simulacao",
            "emitido_em": ev.quando.isoformat() if ev else None, "dados": asdict(_dados_mtr(o))}


@router.post("/{ordem_id}/mtr")
def gerar_mtr(ordem_id: int, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    exigir_gestor(u)
    o = _buscar(db, ordem_id, u)
    try:
        pode_emitir_mtr(u.empresa.tipo, "instalada")  # primeiro: quem pede pode emitir MTR?
    except RegraViolada as e:
        raise _erro(e)
    if o.mtr_numero:
        raise HTTPException(400, f"Esta ordem já tem o MTR {o.mtr_numero}.")
    try:
        pode_emitir_mtr(u.empresa.tipo, o.status)
        emissor = criar_emissor(config.MTR_MODO, config.SIGOR_HOM_CPF, config.SIGOR_HOM_SENHA, config.SIGOR_HOM_UNIDADE)
    except RegraViolada as e:
        raise _erro(e)
    resultado = emissor.emitir(_dados_mtr(o))
    _numero_livre(db, o, "mtr_chave", resultado["numero"], "MTR", u)
    o.mtr_numero, o.mtr_modo = resultado["numero"], resultado["modo"]
    _registrar(o, u, "mtr_gerado", f"{o.mtr_numero} ({o.mtr_modo})")
    db.commit()
    return resultado


# ---------- arquivos (fotos e PDFs) ----------

def arquivo_out(a: Arquivo) -> dict:
    return {"id": a.id, "tipo": a.tipo, "formato": a.formato, "nome": a.nome_original, "tamanho": a.tamanho,
            "enviado_por": a.enviado_por, "quando": a.quando.isoformat()}


@router.post("/{ordem_id}/arquivos", status_code=201)
async def enviar_arquivo(ordem_id: int, tipo: str = Form(...), arquivo: UploadFile = File(...),
                         u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    o = _buscar(db, ordem_id, u)
    if u.papel == "motorista" and not tipo.startswith("foto_"):
        raise HTTPException(403, "O motorista só envia fotos da caçamba.")
    conteudo = await arquivo.read()
    try:
        formato, sha = validar_anexo(tipo, u.empresa.tipo, conteudo)
    except RegraViolada as e:
        raise _erro(e)
    pasta = config.UPLOAD_DIR / str(o.id)
    pasta.mkdir(parents=True, exist_ok=True)
    # Nome aleatório no disco: o nome enviado pelo usuário nunca vira caminho de arquivo.
    nome_disco = f"{tipo}-{secrets.token_hex(8)}.{'jpg' if formato == 'jpeg' else formato}"
    (pasta / nome_disco).write_bytes(conteudo)
    a = Arquivo(ordem_id=o.id, tipo=tipo, formato=formato, nome_original=(arquivo.filename or "arquivo")[:200],
                caminho=f"{o.id}/{nome_disco}", tamanho=len(conteudo), sha256=sha,
                enviado_por=_autor(u), empresa_id=u.empresa_id)
    db.add(a)
    _registrar(o, u, "arquivo_enviado", f"{tipo.replace('_', ' ')}: {a.nome_original}")
    db.commit()
    return arquivo_out(a)


@router.get("/{ordem_id}/arquivos")
def listar_arquivos(ordem_id: int, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    o = _buscar(db, ordem_id, u)
    return [arquivo_out(a) for a in db.scalars(select(Arquivo).where(Arquivo.ordem_id == o.id).order_by(Arquivo.id))]


@arquivos_router.get("/{arquivo_id}")
def baixar_arquivo(arquivo_id: int, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    a = db.get(Arquivo, arquivo_id)
    if not a:
        raise HTTPException(404, "Arquivo não encontrado.")
    _buscar(db, a.ordem_id, u)  # só quem participa da ordem baixa o arquivo
    caminho = (config.UPLOAD_DIR / a.caminho).resolve()
    if config.UPLOAD_DIR.resolve() not in caminho.parents or not caminho.exists():
        raise HTTPException(404, "Arquivo não encontrado.")
    return FileResponse(caminho, media_type=MIME[a.formato], filename=a.nome_original)
