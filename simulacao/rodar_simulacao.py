"""Roda uma simulação do MiroFish (versão offline) sobre o RCC Isgroi, do começo ao fim.

Etapas: envia o documento-base -> monta o grafo -> cria e prepara a simulação ->
roda poucas rodadas -> gera o relatório. Salva tudo em simulacao/resultados/.

Uso (com o MiroFish rodando em http://localhost:5001):
    python rodar_simulacao.py
Só usa a biblioteca padrão do Python.
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path

API = "http://localhost:5001/api"
PASTA = Path(__file__).resolve().parent
SAIDA = PASTA / "resultados"
DOC = PASTA / "rcc_isgroi_contexto.md"
RODADAS = int(sys.argv[1]) if len(sys.argv) > 1 else 5

PEDIDO = (
    "Simule como donos de locadoras de caçambas, motoristas, construtoras, áreas de transbordo e triagem (ATT), "
    "usinas de reciclagem e fiscais de Jundiaí (SP) reagiriam ao lançamento do RCC Isgroi, um sistema que liga "
    "construtora, locadora e destino na mesma viagem de caçamba, com CTR, MTR e CDF organizados e relatório por obra. "
    "Quero prever: quem adotaria primeiro, quais objeções apareceriam (preço, trabalho do motorista, desconfiança com "
    "dados, já usar planilha ou WhatsApp), o que fariam os concorrentes, e que preço pareceria justo. "
    "Responda em português do Brasil."
)

LOG: list[str] = []


def log(msg: str) -> None:
    linha = f"[{datetime.now():%H:%M:%S}] {msg}"
    print(linha, flush=True)
    LOG.append(linha)


def chamar(metodo: str, caminho: str, corpo: dict | None = None, timeout: int = 600) -> dict:
    dados = json.dumps(corpo).encode() if corpo is not None else None
    req = urllib.request.Request(API + caminho, data=dados, method=metodo,
                                 headers={"Content-Type": "application/json"} if dados else {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        texto = e.read().decode("utf-8", "replace")
        raise RuntimeError(f"{metodo} {caminho} -> {e.code}: {texto[:600]}") from None


def enviar_documento() -> dict:
    fronteira = uuid.uuid4().hex
    partes = []
    for nome, valor in (("simulation_requirement", PEDIDO), ("project_name", "RCC Isgroi - Jundiaí"),
                        ("additional_context", "Mercado de caçambas de entulho em Jundiaí, SP, Brasil.")):
        partes.append(f'--{fronteira}\r\nContent-Disposition: form-data; name="{nome}"\r\n\r\n{valor}\r\n'.encode())
    partes.append((f'--{fronteira}\r\nContent-Disposition: form-data; name="files"; filename="{DOC.name}"\r\n'
                   f'Content-Type: text/markdown\r\n\r\n').encode() + DOC.read_bytes() + b"\r\n")
    partes.append(f"--{fronteira}--\r\n".encode())
    req = urllib.request.Request(API + "/graph/ontology/generate", data=b"".join(partes), method="POST",
                                 headers={"Content-Type": f"multipart/form-data; boundary={fronteira}"})
    with urllib.request.urlopen(req, timeout=1800) as r:
        return json.loads(r.read().decode("utf-8"))


def esperar(nome: str, consulta, pronto, falhou, intervalo: int = 15, limite_min: int = 240):
    inicio = time.time()
    ultimo = None
    while time.time() - inicio < limite_min * 60:
        r = consulta()
        d = r.get("data", r)
        if pronto(d):
            log(f"{nome}: pronto ({(time.time() - inicio) / 60:.1f} min)")
            return d
        if falhou(d):
            raise RuntimeError(f"{nome} falhou: {json.dumps(d, ensure_ascii=False)[:800]}")
        msg = d.get("message") or d.get("runner_status") or d.get("status")
        prog = d.get("progress")
        atual = f"{msg} {prog if prog is not None else ''}".strip()
        if atual != ultimo:
            log(f"{nome}: {atual}")
            ultimo = atual
        time.sleep(intervalo)
    raise TimeoutError(f"{nome} passou de {limite_min} minutos")


def salvar(nome: str, conteudo) -> None:
    SAIDA.mkdir(exist_ok=True)
    caminho = SAIDA / nome
    if isinstance(conteudo, (dict, list)):
        caminho.write_text(json.dumps(conteudo, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        caminho.write_text(str(conteudo), encoding="utf-8")


def main() -> int:
    t0 = time.time()
    log(f"Início. Rodadas: {RODADAS}. Documento: {DOC.name}")
    try:
        r = enviar_documento()
        if not r.get("success"):
            raise RuntimeError(f"ontologia: {r}")
        projeto = r["data"]
        pid = projeto["project_id"]
        salvar("01_ontologia.json", projeto)
        log(f"Ontologia criada. Projeto {pid}")

        r = chamar("POST", "/graph/build", {"project_id": pid})
        tid = r["data"]["task_id"]
        esperar("Grafo", lambda: chamar("GET", f"/graph/task/{tid}"),
                lambda d: d.get("status") == "completed", lambda d: d.get("status") == "failed")
        proj = chamar("GET", f"/graph/project/{pid}")["data"]
        gid = proj.get("graph_id")
        salvar("02_projeto.json", proj)

        r = chamar("POST", "/simulation/create", {"project_id": pid, "graph_id": gid,
                                                  "enable_twitter": False, "enable_reddit": True})
        sid = r["data"]["simulation_id"]
        log(f"Simulação criada: {sid}")
        r = chamar("POST", "/simulation/prepare", {"simulation_id": sid})
        ptid = r["data"].get("task_id")
        esperar("Preparação dos agentes",
                lambda: chamar("POST", "/simulation/prepare/status", {"task_id": ptid, "simulation_id": sid}),
                lambda d: d.get("status") in ("completed", "ready") or d.get("already_prepared"),
                lambda d: d.get("status") == "failed")
        salvar("03_perfis.json", chamar("GET", f"/simulation/{sid}/profiles"))

        chamar("POST", "/simulation/start", {"simulation_id": sid, "platform": "reddit", "max_rounds": RODADAS})
        log("Simulação rodando")
        esperar("Simulação", lambda: chamar("GET", f"/simulation/{sid}/run-status"),
                lambda d: d.get("runner_status") in ("completed", "stopped"),
                lambda d: d.get("runner_status") == "failed", intervalo=20)
        salvar("04_posts.json", chamar("GET", f"/simulation/{sid}/posts?platform=reddit&limit=200"))
        salvar("05_estatisticas.json", chamar("GET", f"/simulation/{sid}/agent-stats"))

        r = chamar("POST", "/report/generate", {"simulation_id": sid})
        rtid, rid = r["data"].get("task_id"), r["data"].get("report_id")
        esperar("Relatório", lambda: chamar("POST", "/report/generate/status", {"task_id": rtid, "simulation_id": sid}),
                lambda d: d.get("status") == "completed", lambda d: d.get("status") == "failed", intervalo=20)
        rel = chamar("GET", f"/report/{rid}")["data"]
        salvar("06_relatorio_mirofish.json", rel)
        md = rel.get("markdown_content") or rel.get("content") or json.dumps(rel, ensure_ascii=False, indent=2)
        salvar("06_relatorio_mirofish.md", md)
        log(f"Concluído em {(time.time() - t0) / 60:.1f} min. Resultados em {SAIDA}")
        return 0
    except Exception as e:  # noqa: BLE001
        log(f"ERRO: {e}")
        return 1
    finally:
        salvar("execucao.log", "\n".join(LOG))


if __name__ == "__main__":
    sys.exit(main())
