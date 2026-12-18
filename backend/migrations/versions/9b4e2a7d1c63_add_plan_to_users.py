"""add plan to users

Revision ID: 9b4e2a7d1c63
Revises: 5d2b8f1c9a47
Create Date: 2026-12-18 20:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9b4e2a7d1c63'
down_revision: Union[str, Sequence[str], None] = '5d2b8f1c9a47'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Наявні користувачі отримують Free; нові отримують план з .env (DEFAULT_PLAN).
    op.add_column('users', sa.Column('plan_id', sa.Integer(), nullable=True))
    op.execute("UPDATE users SET plan_id = (SELECT id FROM plans WHERE code = 'free')")
    op.alter_column('users', 'plan_id', nullable=False)
    op.create_foreign_key('users_plan_id_fkey', 'users', 'plans', ['plan_id'], ['id'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('users_plan_id_fkey', 'users', type_='foreignkey')
    op.drop_column('users', 'plan_id')
