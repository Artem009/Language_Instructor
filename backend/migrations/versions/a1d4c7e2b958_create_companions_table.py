"""create companions table

Revision ID: a1d4c7e2b958
Revises: d8f1b6a3e924
Create Date: 2026-12-20 08:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1d4c7e2b958'
down_revision: Union[str, Sequence[str], None] = 'd8f1b6a3e924'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('companions',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=50), nullable=False),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_companions_user_id'), 'companions', ['user_id'], unique=False)
    # Не більше одного активного персонажа на користувача
    op.create_index('uq_companions_user_id_active', 'companions', ['user_id'], unique=True, postgresql_where=sa.text('is_active'))
    # Кожен наявний користувач отримує активну Ельзу (нові отримують її при реєстрації)
    op.execute(
        "INSERT INTO companions (user_id, name, is_active) "
        "SELECT id, 'Elsa', true FROM users"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('uq_companions_user_id_active', table_name='companions', postgresql_where=sa.text('is_active'))
    op.drop_index(op.f('ix_companions_user_id'), table_name='companions')
    op.drop_table('companions')
