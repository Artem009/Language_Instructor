"""add languages and level to users

Revision ID: e6b85b094cbd
Revises: 8e02b5a5c772
Create Date: 2026-12-14 15:07:41.314995

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e6b85b094cbd'
down_revision: Union[str, Sequence[str], None] = '8e02b5a5c772'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Наявні користувачі отримують en / uk / B1 (тимчасовий server_default,
    # після заповнення знімається: нові користувачі отримують значення з .env).
    op.add_column('users', sa.Column('target_language', sa.String(length=8), server_default='en', nullable=False))
    op.add_column('users', sa.Column('native_language', sa.String(length=8), server_default='uk', nullable=False))
    op.add_column('users', sa.Column('level', sa.String(length=2), server_default='B1', nullable=False))
    op.alter_column('users', 'target_language', server_default=None)
    op.alter_column('users', 'native_language', server_default=None)
    op.alter_column('users', 'level', server_default=None)
    op.create_foreign_key('users_target_language_fkey', 'users', 'languages', ['target_language'], ['code'])
    op.create_foreign_key('users_native_language_fkey', 'users', 'languages', ['native_language'], ['code'])
    op.create_check_constraint(
        'ck_users_level', 'users', "level IN ('A1', 'A2', 'B1', 'B2', 'C1', 'C2')"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('ck_users_level', 'users', type_='check')
    op.drop_constraint('users_native_language_fkey', 'users', type_='foreignkey')
    op.drop_constraint('users_target_language_fkey', 'users', type_='foreignkey')
    op.drop_column('users', 'level')
    op.drop_column('users', 'native_language')
    op.drop_column('users', 'target_language')
