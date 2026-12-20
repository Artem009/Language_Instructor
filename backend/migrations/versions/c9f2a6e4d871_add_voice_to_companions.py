"""create tts_voices table, add voice to companions

Revision ID: c9f2a6e4d871
Revises: b5e8d3f1c602
Create Date: 2026-12-20 09:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c9f2a6e4d871'
down_revision: Union[str, Sequence[str], None] = 'b5e8d3f1c602'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Голоси Gemini TTS (стать і стиль за документацією Google Cloud, грудень 2026)
VOICES = [
    ('Achernar', 'female', 'Soft'),
    ('Achird', 'male', 'Friendly'),
    ('Algenib', 'male', 'Gravelly'),
    ('Algieba', 'male', 'Smooth'),
    ('Alnilam', 'male', 'Firm'),
    ('Aoede', 'female', 'Breezy'),
    ('Autonoe', 'female', 'Bright'),
    ('Callirrhoe', 'female', 'Easy-going'),
    ('Charon', 'male', 'Informative'),
    ('Despina', 'female', 'Smooth'),
    ('Enceladus', 'male', 'Breathy'),
    ('Erinome', 'female', 'Clear'),
    ('Fenrir', 'male', 'Excitable'),
    ('Gacrux', 'female', 'Mature'),
    ('Iapetus', 'male', 'Clear'),
    ('Kore', 'female', 'Firm'),
    ('Laomedeia', 'female', 'Upbeat'),
    ('Leda', 'female', 'Youthful'),
    ('Orus', 'male', 'Firm'),
    ('Pulcherrima', 'female', 'Forward'),
    ('Puck', 'male', 'Upbeat'),
    ('Rasalgethi', 'male', 'Informative'),
    ('Sadachbia', 'male', 'Lively'),
    ('Sadaltager', 'male', 'Knowledgeable'),
    ('Schedar', 'male', 'Even'),
    ('Sulafat', 'female', 'Warm'),
    ('Umbriel', 'male', 'Easy-going'),
    ('Vindemiatrix', 'female', 'Gentle'),
    ('Zephyr', 'female', 'Bright'),
    ('Zubenelgenubi', 'male', 'Casual'),
]


def upgrade() -> None:
    """Upgrade schema."""
    voices = op.create_table('tts_voices',
    sa.Column('code', sa.String(length=32), nullable=False),
    sa.Column('gender', sa.String(length=16), nullable=False),
    sa.Column('style', sa.String(length=64), nullable=False),
    sa.Column('is_listed', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.CheckConstraint("gender IN ('female', 'male')", name='ck_tts_voices_gender'),
    sa.PrimaryKeyConstraint('code')
    )
    op.bulk_insert(
        voices,
        [{'code': c, 'gender': g, 'style': s} for c, g, s in VOICES],
    )

    # Наявні персонажі (Ельза, жіночі) отримують Leda, як було в TTS_VOICE; потім default знімаємо.
    op.add_column(
        'companions',
        sa.Column('voice', sa.String(length=32), server_default='Leda', nullable=False),
    )
    op.alter_column('companions', 'voice', server_default=None)
    op.create_index(op.f('ix_companions_voice'), 'companions', ['voice'], unique=False)
    op.create_foreign_key(
        'companions_voice_fkey', 'companions', 'tts_voices', ['voice'], ['code'],
        onupdate='CASCADE',
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('companions_voice_fkey', 'companions', type_='foreignkey')
    op.drop_index(op.f('ix_companions_voice'), table_name='companions')
    op.drop_column('companions', 'voice')
    op.drop_table('tts_voices')
