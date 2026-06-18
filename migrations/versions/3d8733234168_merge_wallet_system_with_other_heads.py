"""merge wallet system with other heads

Revision ID: 3d8733234168
Revises: add_contract_user_fields, add_wallet_system, e6f7a8b9c0d1
Create Date: 2026-05-31 06:35:04.769401

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '3d8733234168'
down_revision = ('add_contract_user_fields', 'add_wallet_system', 'e6f7a8b9c0d1')
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
