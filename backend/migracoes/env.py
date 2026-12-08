"""Liga o Alembic ao banco e aos modelos do RCC Isgroi."""
from alembic import context

from app import models  # noqa: F401  (registra as tabelas no Base.metadata)
from app.database import Base, engine

alvo = Base.metadata


def rodar() -> None:
    conexao_externa = context.config.attributes.get("connection")
    if conexao_externa is not None:
        _configurar_e_rodar(conexao_externa)
        return
    with engine.connect() as conexao:
        _configurar_e_rodar(conexao)


def _configurar_e_rodar(conexao) -> None:
    context.configure(
        connection=conexao,
        target_metadata=alvo,
        render_as_batch=conexao.dialect.name == "sqlite",  # SQLite não altera colunas sem recriar a tabela
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


rodar()
