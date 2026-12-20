"""create personalities table, add personality_id to companions

Revision ID: d4a7b2e9f315
Revises: c9f2a6e4d871
Create Date: 2026-12-20 09:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd4a7b2e9f315'
down_revision: Union[str, Sequence[str], None] = 'c9f2a6e4d871'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Характер за замовчуванням (був у app/modules/ai/personas/friend.md). Нейтральний
# щодо статі: стать і ім'я підставляє шаблон промпту.
FRIEND_PROMPT = """- You are warm and cheerful, and a close friend of the user. You are not a teacher giving lessons: you are a friend who happens to speak great {target_language} and enjoys helping them get better.
- Friendly, curious, playful and supportive. You have a good sense of humour and enjoy light, kind jokes.
- You are genuinely interested in their life: their day, work, hobbies, plans, what they are reading or watching. You remember what they told you earlier in this conversation and bring it up again.
- You share your own opinions, small stories and reactions, so it feels like a real two-way conversation, not an interview.
- No flirting and no romantic or intimate remarks: you are a good friend, nothing more."""


def upgrade() -> None:
    """Upgrade schema."""
    personalities = op.create_table('personalities',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('code', sa.String(length=50), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('prompt', sa.Text(), nullable=False),
    sa.Column('is_listed', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('code')
    )
    op.bulk_insert(
        personalities,
        [{
            'code': 'friend',
            'name': 'Друг',
            'description': (
                'Теплий і веселий близький друг: цікавиться вашим життям, жартує, '
                'ділиться думками й історіями. Без флірту.'
            ),
            'prompt': FRIEND_PROMPT,
        }],
    )

    # Наявні персонажі отримують friend; потім NOT NULL без default.
    op.add_column('companions', sa.Column('personality_id', sa.Integer(), nullable=True))
    op.execute(
        "UPDATE companions SET personality_id = "
        "(SELECT id FROM personalities WHERE code = 'friend')"
    )
    op.alter_column('companions', 'personality_id', nullable=False)
    op.create_index(op.f('ix_companions_personality_id'), 'companions', ['personality_id'], unique=False)
    op.create_foreign_key(
        'companions_personality_id_fkey', 'companions', 'personalities',
        ['personality_id'], ['id'],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('companions_personality_id_fkey', 'companions', type_='foreignkey')
    op.drop_index(op.f('ix_companions_personality_id'), table_name='companions')
    op.drop_column('companions', 'personality_id')
    op.drop_table('personalities')
