"""seed european languages

Revision ID: f3b9d6c2a815
Revises: e2c8f5a1b704
Create Date: 2026-12-29 13:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f3b9d6c2a815'
down_revision: Union[str, Sequence[str], None] = 'e2c8f5a1b704'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# (code, name_en, name_native); усі доступні і для вивчення, і як рідні
LANGUAGES = [
    ('de', 'German', 'Deutsch'),
    ('es', 'Spanish', 'Español'),
    ('fr', 'French', 'Français'),
    ('it', 'Italian', 'Italiano'),
    ('pl', 'Polish', 'Polski'),
]


def upgrade() -> None:
    """Upgrade schema."""
    # Якщо мову вже додано вручну, її рядок (назви й прапорці) не змінюємо.
    insert = sa.text(
        "INSERT INTO languages (code, name_en, name_native, can_target, can_native) "
        "VALUES (:code, :name_en, :name_native, true, true) "
        "ON CONFLICT (code) DO NOTHING"
    )
    for code, name_en, name_native in LANGUAGES:
        op.execute(insert.bindparams(code=code, name_en=name_en, name_native=name_native))


def downgrade() -> None:
    """Downgrade schema."""
    # Видаляємо лише рядки, які збігаються з доданими тут і якими ніхто не користується:
    # на users є FK без каскаду (видалення впало б), stt_prompts видалилися б каскадом
    # разом із доданими вручну підказками, а vocabulary зберігає код мови без FK.
    delete = sa.text(
        "DELETE FROM languages AS l "
        "WHERE l.code = :code AND l.name_en = :name_en AND l.name_native = :name_native "
        "AND l.can_target AND l.can_native "
        "AND NOT EXISTS (SELECT 1 FROM users AS u "
        "WHERE l.code IN (u.target_language, u.native_language)) "
        "AND NOT EXISTS (SELECT 1 FROM stt_prompts AS p "
        "WHERE l.code IN (p.target_language, p.native_language)) "
        "AND NOT EXISTS (SELECT 1 FROM vocabulary AS v "
        "WHERE l.code IN (v.word_lang, v.translation_lang))"
    )
    for code, name_en, name_native in LANGUAGES:
        op.execute(delete.bindparams(code=code, name_en=name_en, name_native=name_native))
