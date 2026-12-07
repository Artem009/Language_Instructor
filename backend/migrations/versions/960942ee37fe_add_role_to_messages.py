"""add role to messages

Revision ID: 960942ee37fe
Revises: a5443fe3a58d
Create Date: 2026-12-07 22:27:12.728605

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '960942ee37fe'
down_revision: Union[str, Sequence[str], None] = 'a5443fe3a58d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Наявні повідомлення писали користувачі, тож server_default 'user' заповнює їх.
    op.add_column(
        'messages',
        sa.Column('role', sa.String(length=16), server_default='user', nullable=False),
    )
    op.create_check_constraint(
        'ck_messages_role', 'messages', "role IN ('user', 'assistant')"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('ck_messages_role', 'messages', type_='check')
    op.drop_column('messages', 'role')
