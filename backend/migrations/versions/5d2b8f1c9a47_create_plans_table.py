"""create plans table

Revision ID: 5d2b8f1c9a47
Revises: 3c9d4e7a1b20
Create Date: 2026-12-18 19:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5d2b8f1c9a47'
down_revision: Union[str, Sequence[str], None] = '3c9d4e7a1b20'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    plans = op.create_table('plans',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('code', sa.String(length=32), nullable=False),
    sa.Column('name', sa.String(length=64), nullable=False),
    sa.Column('dictionary_words_limit', sa.Integer(), nullable=True),
    sa.Column('daily_messages_limit', sa.Integer(), nullable=True),
    sa.Column('daily_voice_minutes_limit', sa.Integer(), nullable=True),
    sa.CheckConstraint('dictionary_words_limit IS NULL OR dictionary_words_limit >= 0', name='ck_plans_dictionary_words_limit'),
    sa.CheckConstraint('daily_messages_limit IS NULL OR daily_messages_limit >= 0', name='ck_plans_daily_messages_limit'),
    sa.CheckConstraint('daily_voice_minutes_limit IS NULL OR daily_voice_minutes_limit >= 0', name='ck_plans_daily_voice_minutes_limit'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('code')
    )
    # Початкові плани; ліміти потім змінюються в БД (UPDATE plans ...).
    # NULL = без обмеження.
    op.bulk_insert(plans, [
        {'code': 'free', 'name': 'Free', 'dictionary_words_limit': 25,
         'daily_messages_limit': 30, 'daily_voice_minutes_limit': 10},
        {'code': 'pro', 'name': 'Pro', 'dictionary_words_limit': None,
         'daily_messages_limit': 300, 'daily_voice_minutes_limit': 60},
    ])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('plans')
