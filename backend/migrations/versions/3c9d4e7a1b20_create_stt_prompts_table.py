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
    # Російська потрібна для пар нижче. Вона прихована (не обирається в профілі, лише вручну в БД);
    # якщо рядок уже додано вручну, нічого не змінюємо.
    op.execute(
        "INSERT INTO languages (code, name_en, name_native, can_target, can_native) "
        "VALUES ('ru', 'Russian', 'Русский', false, false) "
        "ON CONFLICT (code) DO NOTHING"
    )
    # Текст рідною мовою користувача: якими мовами говорить і з якою схожою не плутати.
    # Інші пари додаються вручну в БД (INSERT INTO stt_prompts ...).
    op.bulk_insert(stt_prompts, [
        {'target_language': 'en', 'native_language': 'uk',
         'prompt': 'Користувач говорить англійською та українською мовами. '
                   'Це українська, а не російська.'},
        {'target_language': 'en', 'native_language': 'ru',
         'prompt': 'Пользователь говорит на английском и русском языках. '
                   'Это русский, а не украинский.'},
        {'target_language': 'uk', 'native_language': 'ru',
         'prompt': 'Пользователь говорит на украинском и русском языках, это два разных языка.'},
        {'target_language': 'ru', 'native_language': 'uk',
         'prompt': 'Користувач говорить російською та українською мовами, це дві різні мови.'},
        {'target_language': 'ru', 'native_language': 'en',
         'prompt': 'The user speaks Russian and English. '
                   'This is Russian, not Ukrainian.'},
        {'target_language': 'uk', 'native_language': 'en',
         'prompt': 'The user speaks Ukrainian and English. '
                   'This is Ukrainian, not Russian.'},
    ])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('stt_prompts')
    # Рядок ru у languages лишаємо: його могли додати вручну, і на нього можуть посилатися users.
