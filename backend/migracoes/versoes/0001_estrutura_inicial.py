"""estrutura inicial

Revisão: 0001
Anterior: 
Criada em: 2026-11-16 13:54:15.612531
"""
from alembic import op
import sqlalchemy as sa


revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('empresas',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=160), nullable=False),
    sa.Column('cnpj', sa.String(length=20), nullable=False),
    sa.Column('tipo', sa.String(length=20), nullable=False),
    sa.Column('categoria', sa.String(length=20), nullable=True),
    sa.Column('municipio', sa.String(length=80), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_empresas')),
    sa.UniqueConstraint('cnpj', name=op.f('uq_empresas_cnpj'))
    )
    op.create_table('meta',
    sa.Column('chave', sa.String(length=40), nullable=False),
    sa.Column('valor', sa.String(length=200), nullable=False),
    sa.PrimaryKeyConstraint('chave', name=op.f('pk_meta'))
    )
    op.create_table('cacambas',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('codigo', sa.String(length=20), nullable=False),
    sa.Column('capacidade_m3', sa.Float(), nullable=False),
    sa.Column('em_manutencao', sa.Boolean(), nullable=False),
    sa.Column('ativa', sa.Boolean(), nullable=False),
    sa.Column('transportadora_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['transportadora_id'], ['empresas.id'], name=op.f('fk_cacambas_transportadora_id_empresas')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_cacambas'))
    )
    op.create_table('motoristas',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=120), nullable=False),
    sa.Column('placa', sa.String(length=10), nullable=False),
    sa.Column('ativo', sa.Boolean(), nullable=False),
    sa.Column('transportadora_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['transportadora_id'], ['empresas.id'], name=op.f('fk_motoristas_transportadora_id_empresas')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_motoristas'))
    )
    op.create_table('obras',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=160), nullable=False),
    sa.Column('endereco', sa.String(length=200), nullable=False),
    sa.Column('bairro', sa.String(length=80), nullable=False),
    sa.Column('municipio', sa.String(length=80), nullable=False),
    sa.Column('grande_gerador', sa.Boolean(), nullable=False),
    sa.Column('construtora_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['construtora_id'], ['empresas.id'], name=op.f('fk_obras_construtora_id_empresas')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_obras'))
    )
    op.create_table('ordens',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('obra_id', sa.Integer(), nullable=False),
    sa.Column('transportadora_id', sa.Integer(), nullable=False),
    sa.Column('destinador_id', sa.Integer(), nullable=True),
    sa.Column('classe', sa.String(length=1), nullable=False),
    sa.Column('capacidade_m3', sa.Float(), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('cacamba_id', sa.Integer(), nullable=True),
    sa.Column('motorista_id', sa.Integer(), nullable=True),
    sa.Column('volume_m3', sa.Float(), nullable=True),
    sa.Column('massa_kg', sa.Float(), nullable=True),
    sa.Column('ctr_numero', sa.String(length=40), nullable=True),
    sa.Column('mtr_numero', sa.String(length=40), nullable=True),
    sa.Column('mtr_modo', sa.String(length=20), nullable=True),
    sa.Column('cdf_numero', sa.String(length=40), nullable=True),
    sa.Column('ctr_chave', sa.String(length=40), nullable=True),
    sa.Column('mtr_chave', sa.String(length=40), nullable=True),
    sa.Column('cdf_chave', sa.String(length=40), nullable=True),
    sa.Column('divergencia', sa.Text(), nullable=True),
    sa.Column('instalada_em', sa.DateTime(), nullable=True),
    sa.Column('criado_em', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['cacamba_id'], ['cacambas.id'], name=op.f('fk_ordens_cacamba_id_cacambas')),
    sa.ForeignKeyConstraint(['destinador_id'], ['empresas.id'], name=op.f('fk_ordens_destinador_id_empresas')),
    sa.ForeignKeyConstraint(['motorista_id'], ['motoristas.id'], name=op.f('fk_ordens_motorista_id_motoristas')),
    sa.ForeignKeyConstraint(['obra_id'], ['obras.id'], name=op.f('fk_ordens_obra_id_obras')),
    sa.ForeignKeyConstraint(['transportadora_id'], ['empresas.id'], name=op.f('fk_ordens_transportadora_id_empresas')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_ordens')),
    sa.UniqueConstraint('ctr_chave', name=op.f('uq_ordens_ctr_chave')),
    sa.UniqueConstraint('mtr_chave', name=op.f('uq_ordens_mtr_chave'))
    )
    with op.batch_alter_table('ordens', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_ordens_cdf_chave'), ['cdf_chave'], unique=False)

    op.create_table('usuarios',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=120), nullable=False),
    sa.Column('email', sa.String(length=160), nullable=False),
    sa.Column('senha_hash', sa.String(length=200), nullable=False),
    sa.Column('papel', sa.String(length=20), nullable=False),
    sa.Column('empresa_id', sa.Integer(), nullable=False),
    sa.Column('motorista_id', sa.Integer(), nullable=True),
    sa.Column('ativo', sa.Boolean(), nullable=False),
    sa.ForeignKeyConstraint(['empresa_id'], ['empresas.id'], name=op.f('fk_usuarios_empresa_id_empresas')),
    sa.ForeignKeyConstraint(['motorista_id'], ['motoristas.id'], name=op.f('fk_usuarios_motorista_id_motoristas')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_usuarios'))
    )
    with op.batch_alter_table('usuarios', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_usuarios_email'), ['email'], unique=True)

    op.create_table('arquivos',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('ordem_id', sa.Integer(), nullable=False),
    sa.Column('tipo', sa.String(length=30), nullable=False),
    sa.Column('formato', sa.String(length=10), nullable=False),
    sa.Column('nome_original', sa.String(length=200), nullable=False),
    sa.Column('caminho', sa.String(length=300), nullable=False),
    sa.Column('tamanho', sa.Integer(), nullable=False),
    sa.Column('sha256', sa.String(length=64), nullable=False),
    sa.Column('enviado_por', sa.String(length=200), nullable=False),
    sa.Column('empresa_id', sa.Integer(), nullable=False),
    sa.Column('quando', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['ordem_id'], ['ordens.id'], name=op.f('fk_arquivos_ordem_id_ordens')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_arquivos'))
    )
    with op.batch_alter_table('arquivos', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_arquivos_ordem_id'), ['ordem_id'], unique=False)

    op.create_table('eventos',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('ordem_id', sa.Integer(), nullable=False),
    sa.Column('tipo', sa.String(length=30), nullable=False),
    sa.Column('autor_empresa_id', sa.Integer(), nullable=False),
    sa.Column('autor', sa.String(length=160), nullable=False),
    sa.Column('detalhe', sa.Text(), nullable=False),
    sa.Column('quando', sa.DateTime(), nullable=False),
    sa.Column('lacre', sa.String(length=64), nullable=False),
    sa.ForeignKeyConstraint(['ordem_id'], ['ordens.id'], name=op.f('fk_eventos_ordem_id_ordens')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_eventos'))
    )
    op.create_table('sessoes',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('token_hash', sa.String(length=64), nullable=False),
    sa.Column('usuario_id', sa.Integer(), nullable=False),
    sa.Column('criado_em', sa.DateTime(), nullable=False),
    sa.Column('expira_em', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], name=op.f('fk_sessoes_usuario_id_usuarios')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sessoes'))
    )
    with op.batch_alter_table('sessoes', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_sessoes_token_hash'), ['token_hash'], unique=True)



def downgrade() -> None:
    with op.batch_alter_table('sessoes', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_sessoes_token_hash'))

    op.drop_table('sessoes')
    op.drop_table('eventos')
    with op.batch_alter_table('arquivos', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_arquivos_ordem_id'))

    op.drop_table('arquivos')
    with op.batch_alter_table('usuarios', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_usuarios_email'))

    op.drop_table('usuarios')
    with op.batch_alter_table('ordens', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_ordens_cdf_chave'))

    op.drop_table('ordens')
    op.drop_table('obras')
    op.drop_table('motoristas')
    op.drop_table('cacambas')
    op.drop_table('meta')
    op.drop_table('empresas')
