"""Add uploader_id to documents

Revision ID: 4b8e1d9f3c7a
Revises: 7259892d7d9a
Create Date: 2026-07-05 20:15:00.000000
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '4b8e1d9f3c7a'
down_revision = '7259892d7d9a'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('documents', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column('uploader_id', sa.String(length=36), nullable=True)
        )
        batch_op.create_foreign_key(
            'fk_documents_uploader_id_users',
            'users',
            ['uploader_id'],
            ['id'],
            ondelete='SET NULL',
        )


def downgrade():
    with op.batch_alter_table('documents', schema=None) as batch_op:
        batch_op.drop_constraint('fk_documents_uploader_id_users', type_='foreignkey')
        batch_op.drop_column('uploader_id')
