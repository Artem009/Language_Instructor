"""create stt_prompts table

Revision ID: 3c9d4e7a1b20
Revises: f660e6f52cc0
Create Date: 2026-12-15 16:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3c9d4e7a1b20'
down_revision: Union[str, Sequence[str], None] = 'f660e6f52cc0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    stt_prompts = op.create_table('stt_prompts',
    sa.Column('target_language', sa.String(length=8), nullable=False),
    sa.Column('native_language', sa.String(length=8), nullable=False),
    sa.Column('prompt', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['native_language'], ['languages.code'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['target_language'], ['languages.code'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('target_language', 'native_language')
    )
    # Початкова пара en+uk; інші пари додаються вручну в БД (INSERT INTO stt_prompts ...).
    op.bulk_insert(stt_prompts, [
        {'target_language': 'en', 'native_language': 'uk',
         'prompt': 'Користувач говорить англійською та українською мовами. '
                   'Це українська, а не російська. '
                   'Hi, how are you doing today? Привіт, як справи?'},
    ])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('stt_prompts')
