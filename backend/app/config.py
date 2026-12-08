"""Configurações lidas do ambiente (arquivo .env ou variáveis do sistema).

O nome do produto fica só aqui. Para trocar o nome, mude APP_NAME no .env.
"""
import os
from pathlib import Path

APP_NAME = os.getenv("APP_NAME", "RCC Isgroi")

# Sem Docker: usa um arquivo SQLite local. Com Docker: o docker-compose aponta para o PostgreSQL.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./rcc_isgroi.db")

# MTR: "simulacao" (padrão, nada sai do computador) ou "homologacao" (ambiente de testes da CETESB).
MTR_MODO = os.getenv("MTR_MODO", "simulacao")
SIGOR_HOM_CPF = os.getenv("SIGOR_HOM_CPF", "")
SIGOR_HOM_SENHA = os.getenv("SIGOR_HOM_SENHA", "")
SIGOR_HOM_UNIDADE = os.getenv("SIGOR_HOM_UNIDADE", "")

PRAZO_PADRAO_DIAS = int(os.getenv("PRAZO_PADRAO_DIAS", "7"))
CARREGAR_EXEMPLOS = os.getenv("CARREGAR_EXEMPLOS", "1") == "1"

# Pasta da tela (frontend). Em Docker ela é copiada para /frontend.
FRONTEND_DIR = Path(os.getenv("FRONTEND_DIR", Path(__file__).resolve().parents[2] / "frontend"))

# Arquivos enviados (fotos e PDFs) ficam nesta pasta, fora do banco.
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", Path(__file__).resolve().parents[1] / "uploads"))

# Quanto tempo um login dura, em horas.
SESSAO_HORAS = int(os.getenv("SESSAO_HORAS", "12"))

# Muda quando a estrutura do banco muda. Em DESENVOLVIMENTO o banco é recriado sozinho.
# Antes de ir para o ar, trocar isso por migrações com Alembic (para nunca perder dados).
SCHEMA_VERSAO = "5"
RECRIAR_BANCO_SE_MUDAR = os.getenv("RECRIAR_BANCO_SE_MUDAR", "1") == "1"

# Senha das contas de teste criadas junto com os dados de exemplo.
SENHA_TESTE = os.getenv("SENHA_TESTE", "rcc12345")

# Chave do lacre do histórico (ver app/dominio/auditoria.py). Em produção, troque no .env por
# um valor longo e aleatório e guarde em segredo: quem tem a chave consegue refazer o lacre.
SEGREDO_AUDITORIA = os.getenv("SEGREDO_AUDITORIA", "troque-esta-chave-no-env-antes-de-publicar")
