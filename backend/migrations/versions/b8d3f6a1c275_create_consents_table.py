"""create consents table

Revision ID: b8d3f6a1c275
Revises: c4e8a2d6f913
Create Date: 2026-12-30 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b8d3f6a1c275'
down_revision: Union[str, Sequence[str], None] = 'c4e8a2d6f913'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Згоди наявним користувачам не проставляємо: вони їх ще не давали,
    приймуть самі при наступному вході."""
    op.create_table('consents',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=32), nullable=False),
    sa.Column('version', sa.String(length=16), nullable=False),
    sa.Column('accepted_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("kind IN ('adult', 'terms', 'privacy', 'ai_processing')", name='ck_consents_kind'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'kind', 'version', name='uq_consents_user_kind_version')
    )


def downgrade() -> None:
    """Видаляє таблицю разом з усіма доказами згод."""
    op.drop_table('consents')
