"""drop incestflix table and indexes

Revision ID: 81d84853b3e7
Revises: 97f96c357536
Create Date: 2026-08-03 20:20:52.193987

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '81d84853b3e7'
down_revision: Union[str, Sequence[str], None] = '97f96c357536'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_table('incestflix')
    # Note: status_enum_new enum is retained because milfnut still uses it


def downgrade() -> None:
    """Downgrade schema."""
    op.create_table('incestflix',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('link', sa.String(length=500), nullable=False),
    sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
    sa.Column('status', sa.Enum('Done', 'Pending', 'Failed', name='status_enum_new'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_incestflix_id'), 'incestflix', ['id'], unique=False)
    op.create_index(op.f('ix_incestflix_link'), 'incestflix', ['link'], unique=True)
    op.create_index(op.f('ix_incestflix_status'), 'incestflix', ['status'], unique=False)
