"""keep hands_free_sessions when their room is deleted

Revision ID: c4e8a2d6f913
Revises: a7e4c1d9b352
Create Date: 2026-12-30 09:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c4e8a2d6f913'
down_revision: Union[str, Sequence[str], None] = 'a7e4c1d9b352'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

FK = 'hands_free_sessions_room_id_fkey'


def upgrade() -> None:
    """Видалений чат більше не стирає час режиму розмови: room_id стає NULL.
    Інакше видаленням чату можна було б обнулити денний ліміт хвилин."""
    op.drop_constraint(FK, 'hands_free_sessions', type_='foreignkey')
    op.alter_column('hands_free_sessions', 'room_id', existing_type=sa.Integer(), nullable=True)
    op.create_foreign_key(FK, 'hands_free_sessions', 'rooms', ['room_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    """Сесії видалених чатів не мають кімнати, тож при відкаті їх видаляємо."""
    op.drop_constraint(FK, 'hands_free_sessions', type_='foreignkey')
    op.execute('DELETE FROM hands_free_sessions WHERE room_id IS NULL')
    op.alter_column('hands_free_sessions', 'room_id', existing_type=sa.Integer(), nullable=False)
    op.create_foreign_key(FK, 'hands_free_sessions', 'rooms', ['room_id'], ['id'], ondelete='CASCADE')
