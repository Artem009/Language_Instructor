"""create daily_usage table

Revision ID: c3a7e5f2b810
Revises: 9b4e2a7d1c63
Create Date: 2026-12-18 20:25:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c3a7e5f2b810'
down_revision: Union[str, Sequence[str], None] = '9b4e2a7d1c63'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('daily_usage',
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('date', sa.Date(), nullable=False),
    sa.Column('messages_count', sa.Integer(), server_default='0', nullable=False),
    sa.CheckConstraint('messages_count >= 0', name='ck_daily_usage_messages_count'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', 'date')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('daily_usage')
