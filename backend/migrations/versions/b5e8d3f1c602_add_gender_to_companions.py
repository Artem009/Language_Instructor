"""add gender to companions

Revision ID: b5e8d3f1c602
Revises: a1d4c7e2b958
Create Date: 2026-12-20 08:55:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b5e8d3f1c602'
down_revision: Union[str, Sequence[str], None] = 'a1d4c7e2b958'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Наявні персонажі (Ельза) жіночі, тож server_default 'female' заповнює їх.
    op.add_column(
        'companions',
        sa.Column('gender', sa.String(length=16), server_default='female', nullable=False),
    )
    op.create_check_constraint(
        'ck_companions_gender', 'companions', "gender IN ('female', 'male')"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('ck_companions_gender', 'companions', type_='check')
    op.drop_column('companions', 'gender')
