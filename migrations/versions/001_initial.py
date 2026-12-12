"""Canonical ledger and investigation history."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision = '001'
down_revision = None

def upgrade():
    op.create_table('transactions_v2', sa.Column('txn_id', sa.String(80), primary_key=True), sa.Column('fingerprint', sa.String(64), nullable=False), sa.Column('record', postgresql.JSONB(), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), nullable=False))
    op.create_table('investigations', sa.Column('id', sa.String(36), primary_key=True), sa.Column('payload', postgresql.JSONB(), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), nullable=False))
    op.create_table('enrichments', sa.Column('txn_id', sa.String(80), primary_key=True), sa.Column('payload', postgresql.JSONB(), nullable=False))

def downgrade():
    op.drop_table('enrichments')
    op.drop_table('investigations')
    op.drop_table('transactions_v2')
