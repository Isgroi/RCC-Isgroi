"""Caçamba única por ordem ativa e versão da ordem

Duas proteções contra duas pessoas mexendo ao mesmo tempo:
- ordens.cacamba_em_uso (única): a mesma caçamba não entra em duas ordens ativas;
- ordens.versao: a segunda pessoa a gravar a mesma ordem é avisada em vez de apagar a primeira.

Revisão: 0002
Anterior: 0001
"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("ordens", schema=None) as batch_op:
        batch_op.add_column(sa.Column("cacamba_em_uso", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("versao", sa.Integer(), nullable=False, server_default="1"))
    # Ordens que já estão ativas passam a marcar a caçamba em uso.
    op.execute("UPDATE ordens SET cacamba_em_uso = cacamba_id "
               "WHERE status IN ('aceito', 'instalada', 'retirada') AND cacamba_id IS NOT NULL")
    with op.batch_alter_table("ordens", schema=None) as batch_op:
        batch_op.create_unique_constraint(batch_op.f("uq_ordens_cacamba_em_uso"), ["cacamba_em_uso"])


def downgrade() -> None:
    with op.batch_alter_table("ordens", schema=None) as batch_op:
        batch_op.drop_constraint(batch_op.f("uq_ordens_cacamba_em_uso"), type_="unique")
        batch_op.drop_column("versao")
        batch_op.drop_column("cacamba_em_uso")
