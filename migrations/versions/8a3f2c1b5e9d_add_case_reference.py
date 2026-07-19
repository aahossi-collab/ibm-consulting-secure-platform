"""Add reference field to cases

Revision ID: 8a3f2c1b5e9d
Revises: 4b8e1d9f3c7a
Create Date: 2026-07-10 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '8a3f2c1b5e9d'
down_revision = '4b8e1d9f3c7a'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('cases', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                'reference',
                sa.String(length=20),
                nullable=True,
            )
        )
        batch_op.create_unique_constraint('uq_cases_reference', ['reference'])
        batch_op.create_index('ix_cases_reference', ['reference'])


def downgrade():
    with op.batch_alter_table('cases', schema=None) as batch_op:
        batch_op.drop_index('ix_cases_reference')
        batch_op.drop_constraint('uq_cases_reference', type_='unique')
        batch_op.drop_column('reference')
