"""seed stt prompts for european languages paired with ukrainian

Revision ID: a7e4c1d9b352
Revises: f3b9d6c2a815
Create Date: 2026-12-29 13:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a7e4c1d9b352'
down_revision: Union[str, Sequence[str], None] = 'f3b9d6c2a815'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# (мова навчання, рідна мова, підказка рідною мовою користувача)
PROMPTS = [
    # Рідна українська
    ('de', 'uk', 'Користувач говорить німецькою та українською мовами. '
                 'Це українська, а не російська.'),
    ('es', 'uk', 'Користувач говорить іспанською та українською мовами. '
                 'Це українська, а не російська.'),
    ('fr', 'uk', 'Користувач говорить французькою та українською мовами. '
                 'Це українська, а не російська.'),
    ('it', 'uk', 'Користувач говорить італійською та українською мовами. '
                 'Це українська, а не російська.'),
    ('pl', 'uk', 'Користувач говорить польською та українською мовами. '
                 'Це українська, а не російська.'),
    # Вивчають українську
    ('uk', 'de', 'Der Nutzer spricht Ukrainisch und Deutsch. '
                 'Das ist Ukrainisch, nicht Russisch.'),
    ('uk', 'es', 'El usuario habla ucraniano y español. '
                 'Es ucraniano, no ruso.'),
    ('uk', 'fr', "L'utilisateur parle ukrainien et français. "
                 "C'est de l'ukrainien, pas du russe."),
    ('uk', 'it', "L'utente parla ucraino e italiano. "
                 'È ucraino, non russo.'),
    ('uk', 'pl', 'Użytkownik mówi po ukraińsku i po polsku. '
                 'To jest ukraiński, a nie rosyjski.'),
]


def upgrade() -> None:
    """Upgrade schema."""
    # Підказку, яку вже додано вручну для цієї пари, не змінюємо.
    insert = sa.text(
        "INSERT INTO stt_prompts (target_language, native_language, prompt) "
        "VALUES (:target, :native, :prompt) "
        "ON CONFLICT (target_language, native_language) DO NOTHING"
    )
    for target, native, prompt in PROMPTS:
        op.execute(insert.bindparams(target=target, native=native, prompt=prompt))


def downgrade() -> None:
    """Downgrade schema."""
    # Видаляємо лише підказки з нашим текстом: додані або змінені вручну лишаються.
    delete = sa.text(
        "DELETE FROM stt_prompts "
        "WHERE target_language = :target AND native_language = :native AND prompt = :prompt"
    )
    for target, native, prompt in PROMPTS:
        op.execute(delete.bindparams(target=target, native=native, prompt=prompt))
