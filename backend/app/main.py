"""Ponto de entrada do servidor.

Rodar sem Docker (dentro da pasta backend):  uvicorn app.main:app --reload
Depois abra http://localhost:8000 (tela) ou http://localhost:8000/docs (todas as rotas da API).
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.responses import FileResponse
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.orm.exc import StaleDataError

from . import config
from sqlalchemy import inspect

from .api import auth, cadastros, gestao, ordens, painel, simulacao
from .database import Base, SessionLocal, engine
from .seed import carregar_exemplos


def preparar_banco() -> None:
    """Deixa o banco na estrutura mais nova aplicando as migrações (pasta migracoes/).

    Diferente da versão antiga, mudar a estrutura NÃO apaga mais os dados: cada mudança vira uma
    migração que o Alembic aplica por cima do que já existe, no SQLite e no PostgreSQL.
    """
    from pathlib import Path

    from alembic import command
    from alembic.config import Config

    pasta = Path(__file__).resolve().parents[1]
    cfg = Config(str(pasta / "alembic.ini"))
    cfg.set_main_option("script_location", str(pasta / "migracoes"))
    cfg.set_main_option("version_locations", str(pasta / "migracoes" / "versoes"))
    insp = inspect(engine)
    if insp.has_table("ordens") and not insp.has_table("alembic_version"):
        # Banco de teste criado antes das migrações existirem: não dá para saber a estrutura dele.
        if not config.RECRIAR_BANCO_SE_MUDAR:
            raise RuntimeError("O banco foi criado antes das migrações. Faça backup e apague-o, "
                               "ou ligue RECRIAR_BANCO_SE_MUDAR=1 para recomeçar do zero.")
        print(f"[{config.APP_NAME}] Banco antigo, de antes das migrações. Recriando o banco de teste.")
        Base.metadata.drop_all(engine)
    with engine.begin() as conexao:
        cfg.attributes["connection"] = conexao
        command.upgrade(cfg, "head")
    if config.SEGREDO_AUDITORIA.startswith("troque-"):
        print(f"[{config.APP_NAME}] AVISO: SEGREDO_AUDITORIA está com o valor de exemplo. "
              "Serve para teste local; troque no .env antes de publicar.")


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    preparar_banco()
    if config.CARREGAR_EXEMPLOS:
        with SessionLocal() as db:
            carregar_exemplos(db)
    yield


app = FastAPI(title=config.APP_NAME, version="0.1.0", lifespan=ciclo_de_vida)
def _politica_de_conteudo() -> str:
    """CSP: o navegador só roda o script da própria página (pelo hash), nada injetado."""
    import base64
    import hashlib
    import re as _re
    try:
        html = (config.FRONTEND_DIR / "index.html").read_text(encoding="utf-8")
        hashes = " ".join(f"'sha256-{base64.b64encode(hashlib.sha256(s.encode('utf-8')).digest()).decode()}'"
                          for s in _re.findall(r"<script>(.*?)</script>", html, _re.S))
    except OSError:
        hashes = ""
    return ("default-src 'self'; "
            f"script-src 'self' {hashes}; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "img-src 'self' data: blob:; frame-src blob:; connect-src 'self'; worker-src 'self'; "
            "manifest-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'")


_csp_cache: dict = {}


def politica_de_conteudo() -> str:
    """Recalcula quando a página muda (o hash do script muda junto)."""
    try:
        marca = (config.FRONTEND_DIR / "index.html").stat().st_mtime
    except OSError:
        marca = None
    if _csp_cache.get("marca") != marca or "csp" not in _csp_cache:
        _csp_cache.update(marca=marca, csp=_politica_de_conteudo())
    return _csp_cache["csp"]


CABECALHOS = {
    "X-Content-Type-Options": "nosniff",           # o navegador não "adivinha" o tipo de um arquivo
    "X-Frame-Options": "DENY",                     # ninguém coloca o sistema dentro de outro site
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(self), geolocation=(), microphone=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}


@app.middleware("http")
async def cabecalhos_de_seguranca(request: Request, call_next):
    resposta = await call_next(request)
    resposta.headers.setdefault("Content-Security-Policy", politica_de_conteudo())
    for k, v in CABECALHOS.items():
        resposta.headers.setdefault(k, v)
    if request.url.path.startswith("/api/"):
        resposta.headers.setdefault("Cache-Control", "no-store")  # dados não ficam guardados no navegador
    return resposta


app.include_router(auth.router)
app.include_router(cadastros.router)
app.include_router(gestao.router)
app.include_router(simulacao.router)
app.include_router(painel.router)
app.include_router(ordens.router)
app.include_router(ordens.arquivos_router)


CAMPOS = {"obra_id": "obra", "transportadora_id": "locadora", "classe": "classe do resíduo",
          "capacidade_m3": "tamanho da caçamba", "cacamba_id": "caçamba", "motorista_id": "motorista",
          "volume_m3": "volume", "destinador_id": "destino", "ctr_numero": "número do CTR", "massa_kg": "peso",
          "divergencia": "divergência", "observacao": "observação", "numero": "número", "nome": "nome",
          "endereco": "endereço", "bairro": "bairro", "municipio": "município", "codigo": "código",
          "placa": "placa", "email": "e-mail", "senha": "senha", "papel": "papel", "tipo": "tipo do arquivo",
          "arquivo": "arquivo", "atual": "senha atual", "motivo": "motivo", "nova": "nova senha", "nova_senha": "nova senha"}


def _mensagem(erro: dict) -> str:
    campo = next((str(x) for x in reversed(erro.get("loc", [])) if isinstance(x, str) and x != "body"), "")
    nome = CAMPOS.get(campo, campo or "dados")
    t, ctx = erro.get("type", ""), erro.get("ctx") or {}
    if t == "missing":
        return f"Falta preencher: {nome}."
    if t in ("string_too_short",):
        return f"{nome.capitalize()}: muito curto (mínimo {ctx.get('min_length')} caracteres)."
    if t in ("string_too_long",):
        return f"{nome.capitalize()}: muito longo (máximo {ctx.get('max_length')} caracteres)."
    if t in ("greater_than", "greater_than_equal"):
        return f"{nome.capitalize()}: precisa ser maior que {ctx.get('gt', ctx.get('ge'))}."
    if t in ("less_than", "less_than_equal"):
        return f"{nome.capitalize()}: precisa ser no máximo {ctx.get('le', ctx.get('lt'))}."
    if t == "string_pattern_mismatch":
        return f"{nome.capitalize()}: valor não aceito."
    if t.startswith(("int_", "float_")) or t in ("finite_number",):
        return f"{nome.capitalize()}: precisa ser um número."
    if t.startswith("string_"):
        return f"{nome.capitalize()}: precisa ser um texto."
    if t.startswith("bool_"):
        return f"{nome.capitalize()}: precisa ser sim ou não."
    if t == "value_error" and "caractere" in erro.get("msg", ""):
        return f"{nome.capitalize()}: tem um caractere inválido."
    return f"{nome.capitalize()}: valor inválido."


@app.exception_handler(DataError)
async def valor_fora_do_banco(request: Request, exc: DataError):
    """Valor que o banco não guarda (número grande demais, caractere inválido): vira aviso, não erro 500."""
    return JSONResponse(status_code=400, content={"detail": "Algum valor está fora do permitido "
                                                            "(número grande demais ou caractere inválido)."})


@app.exception_handler(IntegrityError)
async def numero_repetido(request: Request, exc: IntegrityError):
    """Última barreira: o banco recusa o que duas pessoas tentaram gravar ao mesmo tempo."""
    texto = str(exc.orig)
    if "cacamba_em_uso" in texto:
        msg = "Essa caçamba acabou de ser reservada para outra ordem. Escolha outra."
    elif "ctr_chave" in texto or "mtr_chave" in texto:
        msg = "Este número já foi usado em outra viagem. Confira o documento e tente de novo."
    else:
        msg = "Esse registro já existe ou conflita com outro. Atualize a tela e tente de novo."
    return JSONResponse(status_code=409, content={"detail": msg})


@app.exception_handler(StaleDataError)
async def mexeram_junto(request: Request, exc: StaleDataError):
    """Duas pessoas mexeram na mesma ordem ao mesmo tempo: a segunda não apaga o que a primeira fez."""
    return JSONResponse(status_code=409, content={"detail": "Outra pessoa acabou de atualizar esta ordem. "
                                                            "Atualize a tela e confira antes de repetir."})


@app.exception_handler(RequestValidationError)
async def erro_de_formulario(request: Request, exc: RequestValidationError):
    """Troca a lista técnica (em inglês) por uma frase em português que diz qual campo corrigir."""
    erros = exc.errors()
    frases = list(dict.fromkeys(_mensagem(e) for e in erros))
    return JSONResponse(status_code=422, content={"detail": " ".join(frases[:3]), "campos": [
        next((str(x) for x in reversed(e.get("loc", [])) if isinstance(x, str) and x != "body"), "") for e in erros]})


@app.get("/api/saude")
def saude():
    return {"ok": True, "app": config.APP_NAME, "mtr_modo": config.MTR_MODO}


PWA_DIR = config.FRONTEND_DIR / "pwa"
ICONES = {"icone-192.png", "icone-512.png", "icone-maskable-512.png", "apple-touch-icon.png"}


@app.get("/manifest.webmanifest", include_in_schema=False)
def manifesto():
    return FileResponse(PWA_DIR / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js", include_in_schema=False)
def service_worker():
    # Sem cache no navegador: assim uma versão nova do app chega logo ao celular.
    return FileResponse(PWA_DIR / "sw.js", media_type="text/javascript",
                        headers={"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"})


@app.get("/app/{nome}", include_in_schema=False)
def icone(nome: str):
    if nome not in ICONES:  # só os ícones conhecidos; nada de caminho livre
        return JSONResponse({"detail": "Não encontrado."}, status_code=404)
    return FileResponse(PWA_DIR / nome, media_type="image/png",
                        headers={"Cache-Control": "public, max-age=86400"})


@app.get("/", include_in_schema=False)
def tela():
    pagina = config.FRONTEND_DIR / "index.html"
    if pagina.exists():
        return FileResponse(pagina)
    return {"aviso": "Tela não encontrada. Abra /docs para usar a API."}
