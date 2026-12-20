"""add default_intonation to personalities, intonation to companions

Revision ID: e2c8f5a1b704
Revises: d4a7b2e9f315
Create Date: 2026-12-20 09:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e2c8f5a1b704'
down_revision: Union[str, Sequence[str], None] = 'd4a7b2e9f315'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Інтонація характеру friend: колишній TTS_INSTRUCTIONS без "young woman"
# (стать тепер дає голос персонажа).
FRIEND_INTONATION = (
    "Warm, gentle and friendly, like chatting with a close friend. "
    "Relaxed, natural pace."
)


def upgrade() -> None:
    """Upgrade schema."""
    # Додаємо з тимчасовим default, щоб заповнити наявні характери, потім знімаємо його.
    op.add_column(
        'personalities',
        sa.Column('default_intonation', sa.Text(), server_default='', nullable=False),
    )
    op.alter_column('personalities', 'default_intonation', server_default=None)
    op.execute(
        sa.text(
            "UPDATE personalities SET default_intonation = :intonation WHERE code = 'friend'"
        ).bindparams(intonation=FRIEND_INTONATION)
    )
    # NULL = інтонація за замовчуванням характеру
    op.add_column('companions', sa.Column('intonation', sa.Text(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('companions', 'intonation')
    op.drop_column('personalities', 'default_intonation')
