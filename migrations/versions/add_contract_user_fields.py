"""Add user identity and contract signature fields

Revision ID: add_contract_user_fields
Revises: add_notifications_table
Create Date: 2026-05-30

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_contract_user_fields'
down_revision = 'add_notifications_table'
branch_labels = None
depends_on = None


def upgrade():
    # Add fields to users table
    with op.batch_alter_table('users', schema=None) as batch_op:
        try:
            batch_op.add_column(sa.Column('gender', sa.String(length=10), nullable=True))
        except Exception as e:
            print(f"Skipping adding gender column (may already exist): {e}")
        
        try:
            batch_op.add_column(sa.Column('id_card', sa.String(length=20), nullable=True))
        except Exception as e:
            print(f"Skipping adding id_card column (may already exist): {e}")
    
    # Add fields to contracts table
    with op.batch_alter_table('contracts', schema=None) as batch_op:
        try:
            batch_op.add_column(sa.Column('public_id', sa.String(length=32), nullable=True))
            batch_op.create_unique_constraint('uq_contract_public_id', ['public_id'])
        except Exception as e:
            print(f"Skipping adding public_id column (may already exist): {e}")
        
        try:
            batch_op.add_column(sa.Column('landlord_signature', sa.String(length=50), nullable=True))
        except Exception as e:
            print(f"Skipping adding landlord_signature column (may already exist): {e}")
        
        try:
            batch_op.add_column(sa.Column('tenant_signature', sa.String(length=50), nullable=True))
        except Exception as e:
            print(f"Skipping adding tenant_signature column (may already exist): {e}")
        
        try:
            batch_op.add_column(sa.Column('signed_at', sa.DateTime(), nullable=True))
        except Exception as e:
            print(f"Skipping adding signed_at column (may already exist): {e}")


def downgrade():
    # Remove fields from contracts table
    with op.batch_alter_table('contracts', schema=None) as batch_op:
        batch_op.drop_constraint('uq_contract_public_id', type_='unique')
        batch_op.drop_column('signed_at')
        batch_op.drop_column('tenant_signature')
        batch_op.drop_column('landlord_signature')
        batch_op.drop_column('public_id')
    
    # Remove fields from users table
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_column('id_card')
        batch_op.drop_column('gender')
