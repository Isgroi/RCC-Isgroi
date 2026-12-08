"""Resultados da simulação de mercado feita com o MiroFish (rodar_simulacao.py).

O MiroFish roda separado (Docker, http://localhost:3000 e :5001). Aqui o sistema só mostra
o último resultado salvo em simulacao/resultados/. Só administradores veem.
"""
import json
import os
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException

from ..models import Usuario
from .deps import usuario_atual

router = APIRouter(prefix="/api/simulacao", tags=["simulação de mercado"])

PASTA = Path(os.getenv("SIMULACAO_DIR", Path(__file__).resolve().parents[3] / "simulacao" / "resultados"))
MIROFISH_URL = os.getenv("MIROFISH_URL", "http://localhost:3000")


def _ler(nome: str):
    p = PASTA / nome
    if not p.exists():
        return None
    texto = p.read_text(encoding="utf-8", errors="replace")
    if nome.endswith(".json"):
        try:
            return json.loads(texto)
        except ValueError:
            return None
    return texto


@router.get("")
def ultimo_resultado(u: Usuario = Depends(usuario_atual)):
    if u.papel != "admin":
        raise HTTPException(403, "Só administradores veem a simulação de mercado.")
    perfis = _ler("03_perfis.json")
    posts = _ler("04_posts.json")
    lista_perfis = (perfis or {}).get("data", perfis) if isinstance(perfis, dict) else perfis
    if isinstance(lista_perfis, dict):
        lista_perfis = lista_perfis.get("profiles") or lista_perfis.get("items") or []
    lista_posts = (posts or {}).get("data", posts) if isinstance(posts, dict) else posts
    if isinstance(lista_posts, dict):
        lista_posts = lista_posts.get("posts") or lista_posts.get("items") or []
    return {
        "mirofish_url": MIROFISH_URL,
        "existe": (PASTA / "execucao.log").exists(),
        "relatorio": _ler("06_relatorio_mirofish.md"),
        "log": _ler("execucao.log"),
        "perfis": (lista_perfis or [])[:40],
        "posts": (lista_posts or [])[:60],
    }
