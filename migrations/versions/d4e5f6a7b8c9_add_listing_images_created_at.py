"""add listing_images created_at

Revision ID: d4e5f6a7b8c9
Revises: c1d2e3f4a5b6
Create Date: 2026-05-30 16:12:30.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd4e5f6a7b8c9'
down_revision = 'c1d2e3f4a5b6'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'listing_images',
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )


def downgrade():
    op.drop_column('listing_images', 'created_at')
