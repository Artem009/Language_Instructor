"""drop vocabulary language defaults

Revision ID: f660e6f52cc0
Revises: e6b85b094cbd
Create Date: 2026-12-14 15:20:46.205240

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f660e6f52cc0'
down_revision: Union[str, Sequence[str], None] = 'e6b85b094cbd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Мови слова тепер завжди задає сервіс з профілю користувача: дефолти en / uk не потрібні.
    op.alter_column('vocabulary', 'word_lang', server_default=None)
    op.alter_column('vocabulary', 'translation_lang', server_default=None)


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column('vocabulary', 'word_lang', server_default='en')
    op.alter_column('vocabulary', 'translation_lang', server_default='uk')
