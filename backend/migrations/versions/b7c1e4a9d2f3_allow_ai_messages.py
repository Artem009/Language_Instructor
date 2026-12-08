"""allow ai messages: nullable user_id + role/author check

Revision ID: b7c1e4a9d2f3
Revises: 960942ee37fe
Create Date: 2026-12-07 23:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7c1e4a9d2f3'
down_revision: Union[str, Sequence[str], None] = '960942ee37fe'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Відповідь AI не має автора-користувача.
    op.alter_column('messages', 'user_id', existing_type=sa.Integer(), nullable=True)
    op.create_check_constraint(
        'ck_messages_role_author',
        'messages',
        "(role = 'user' AND user_id IS NOT NULL) OR (role = 'assistant' AND user_id IS NULL)",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('ck_messages_role_author', 'messages', type_='check')
    # Відповіді AI не мають user_id, тож без них колонку не зробити NOT NULL.
    op.execute("DELETE FROM messages WHERE user_id IS NULL")
    op.alter_column('messages', 'user_id', existing_type=sa.Integer(), nullable=False)
