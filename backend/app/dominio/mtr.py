"""Geração de MTR.

Dois modos:
- "simulacao" (padrão): gera um número SIM-... sem nenhum valor oficial. Nada sai do computador.
- "homologacao": conversa com o AMBIENTE DE TESTES da CETESB (SIGOR-MTR).
  Exige usuário cadastrado na homologação. Nunca aponta para produção.

Endereços e operações tirados do "Manual de Integração Web Service SIGOR-MTR"
(versão 1.10, 26/12/2022). O formato exato do JSON do manifesto ainda precisa ser
conferido no manual antes do primeiro teste real em homologação.
"""
from __future__ import annotations

import json
import secrets
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

from .ordens import RegraViolada, Status, TipoEmpresa

URL_HOMOLOGACAO = "https://mtrr-hom.cetesb.sp.gov.br/apiws/rest"
URL_PRODUCAO = "https://mtrr.cetesb.sp.gov.br/apiws/rest"  # NÃO usar neste projeto


@dataclass
class DadosMTR:
    gerador_nome: str
    gerador_cnpj: str
    obra_endereco: str
    transportador_nome: str
    transportador_cnpj: str
    motorista: str
    placa: str
    destinador_nome: str
    destinador_cnpj: str
    residuo_codigo: str      # código IBAMA (capítulo 17 para RCC)
    classe: str              # A, B, C ou D (CONAMA 307)
    quantidade: float
    unidade: str = "m³"
    acondicionamento: str = "Caçamba estacionária"


# Códigos de exemplo da lista do IBAMA (capítulo 17). Conferir antes de usar.
CODIGO_IBAMA_POR_CLASSE = {
    "A": "17 09 04",
    "B": "17 09 04",
    "C": "17 09 04",
    "D": "17 09 03*",
}


def pode_emitir_mtr(ator: TipoEmpresa | str, status: Status | str) -> None:
    """Na API da CETESB, só o gerador emite MTR. E faz sentido emitir antes do transporte."""
    if TipoEmpresa(ator) != TipoEmpresa.CONSTRUTORA:
        raise RegraViolada("Só a construtora (gerador do resíduo) pode emitir o MTR.")
    if Status(status) not in {Status.ACEITO, Status.INSTALADA, Status.RETIRADA}:
        raise RegraViolada("O MTR é emitido depois do aceite e antes do recebimento no destino.")


class SimuladorMTR:
    modo = "simulacao"

    def emitir(self, dados: DadosMTR) -> dict:
        numero = "SIM-" + datetime.now(timezone.utc).strftime("%y%m%d") + secrets.token_hex(3).upper()
        return {"numero": numero, "modo": self.modo, "valido": False,
                "dados": asdict(dados),
                "aviso": "MTR simulado, sem validade. Não foi enviado à CETESB."}


class ClienteSigorHomologacao:
    """Cliente do ambiente de TESTES do SIGOR-MTR. Recusa qualquer endereço de produção."""
    modo = "homologacao"

    def __init__(self, cpf: str, senha: str, unidade: str, base_url: str = URL_HOMOLOGACAO):
        if "-hom" not in base_url:
            raise RegraViolada("Este projeto só pode usar o ambiente de homologação (testes) da CETESB.")
        if not (cpf and senha and unidade):
            raise RegraViolada("Faltam CPF, senha ou unidade de teste do SIGOR (veja o arquivo .env).")
        self.base_url, self.cpf, self.senha, self.unidade = base_url.rstrip("/"), cpf, senha, unidade
        self._token: str | None = None

    def _post(self, caminho: str, corpo: dict | list | None, token: str | None = None) -> bytes:
        req = urllib.request.Request(self.base_url + "/" + caminho, method="POST",
                                     data=json.dumps(corpo or {}).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        if token:
            req.add_header("Authorization", "Bearer " + token)
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read()

    def obter_token(self) -> str:
        # O manual pede para guardar o token e não pedir um novo a cada chamada.
        if not self._token:
            resp = json.loads(self._post("gettoken", {"cpfCnpj": self.cpf, "senha": self.senha,
                                                      "unidade": self.unidade}))
            self._token = resp.get("objetoResposta") or resp.get("token") or ""
            if not self._token:
                raise RegraViolada("A CETESB não devolveu o token. Confira usuário e unidade de teste.")
        return self._token

    def emitir(self, dados: DadosMTR) -> dict:
        # TODO: montar o JSON exatamente como o manual descreve em salvarManifestoLote.
        raise NotImplementedError("Conferir o formato de salvarManifestoLote no manual antes de ativar.")

    def baixar_pdf(self, numero: str) -> bytes:
        return self._post(f"downloadManifesto/{numero}", None, self.obter_token())


def criar_emissor(modo: str, cpf: str = "", senha: str = "", unidade: str = ""):
    if modo == "simulacao":
        return SimuladorMTR()
    if modo == "homologacao":
        return ClienteSigorHomologacao(cpf, senha, unidade)
    raise RegraViolada("MTR_MODO deve ser 'simulacao' ou 'homologacao'. Produção não é permitida.")
