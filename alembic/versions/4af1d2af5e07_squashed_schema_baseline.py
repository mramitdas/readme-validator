"""squashed schema baseline

Consolidates all prior migrations into a single baseline that creates the
current SwiftGrab schema from scratch:

  - milfnut     : site video links (status enum status_enum_new)
  - meta        : host registry (domain, last crawled link, host_url)
  - app_settings: persisted runtime settings

Revision ID: 4af1d2af5e07
Revises:
Create Date: 2026-08-13 16:05:45.505593

"""
import enum
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '4af1d2af5e07'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


STATUS_ENUM = postgresql.ENUM(
    "Done", "Pending", "Failed", name="status_enum_new"
)


def upgrade() -> None:
    """Upgrade schema."""
    # --- milfnut ---------------------------------------------------------
    op.create_table(
        'milfnut',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('link', sa.String(length=500), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('status', STATUS_ENUM, nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_milfnut_id'), 'milfnut', ['id'], unique=False)
    op.create_index(op.f('ix_milfnut_link'), 'milfnut', ['link'], unique=True)
    op.create_index(op.f('ix_milfnut_status'), 'milfnut', ['status'], unique=False)

    # --- meta ------------------------------------------------------------
    op.create_table(
        'meta',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('domain', sa.String(length=255), nullable=False),
        sa.Column('link', sa.String(length=500), nullable=False),
        sa.Column('host_url', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_meta_domain'), 'meta', ['domain'], unique=True)
    op.create_index(op.f('ix_meta_id'), 'meta', ['id'], unique=False)
    op.create_index(op.f('ix_meta_link'), 'meta', ['link'], unique=False)

    # --- app_settings -----------------------------------------------------
    op.create_table(
        'app_settings',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('key', sa.String(length=100), nullable=False),
        sa.Column('value', sa.String(length=500), server_default=sa.text("''"), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_app_settings_id'), 'app_settings', ['id'], unique=False)
    op.create_index(op.f('ix_app_settings_key'), 'app_settings', ['key'], unique=True)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_app_settings_key'), table_name='app_settings')
    op.drop_index(op.f('ix_app_settings_id'), table_name='app_settings')
    op.drop_table('app_settings')

    op.drop_index(op.f('ix_meta_link'), table_name='meta')
    op.drop_index(op.f('ix_meta_id'), table_name='meta')
    op.drop_index(op.f('ix_meta_domain'), table_name='meta')
    op.drop_table('meta')

    op.drop_index(op.f('ix_milfnut_status'), table_name='milfnut')
    op.drop_index(op.f('ix_milfnut_link'), table_name='milfnut')
    op.drop_index(op.f('ix_milfnut_id'), table_name='milfnut')
    op.drop_table('milfnut')

    STATUS_ENUM.drop(op.get_bind())