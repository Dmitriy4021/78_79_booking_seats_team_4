"""add cafe photo foreign key.

Revision ID: 3b872f800f8d
Revises: d7ab8a543799
Create Date: 2026-11-20 00:39:19.188068

"""
from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '3b872f800f8d'
down_revision: str | Sequence[str] | None = 'd7ab8a543799'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("""
        UPDATE cafes
        SET photo_id = NULL
        WHERE photo_id IS NOT NULL
        AND NOT EXISTS (
            SELECT 1
            FROM media
            WHERE media.id = cafes.photo_id
        )
    """)

    op.create_foreign_key(
        'fk_cafes_photo_id_media',
        'cafes',
        'media',
        ['photo_id'],
        ['id'],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(
        'fk_cafes_photo_id_media',
        'cafes',
        type_='foreignkey',
    )
