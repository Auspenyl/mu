"""Add notifications table

Revision ID: add_notifications_table
Revises: expand_reviews_comments
Create Date: 2025-05-27

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect as sa_inspect


# revision identifiers, used by Alembic.
revision = 'add_notifications_table'
down_revision = 'expand_reviews_comments'
branch_labels = None
depends_on = None


def upgrade():
    # 检查表是否已存在
    connection = op.get_bind()
    inspector = sa_inspect(connection)
    tables = inspector.get_table_names()
    
    if 'notifications' not in tables:
        # 创建 notifications 表
        op.create_table('notifications',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('recipient_id', sa.Integer(), nullable=False),
        sa.Column('sender_id', sa.Integer(), nullable=True),
        sa.Column('notification_type', sa.String(50), nullable=False),
        sa.Column('related_id', sa.Integer(), nullable=True),
        sa.Column('related_type', sa.String(50), nullable=True),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('is_read', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.ForeignKeyConstraint(['recipient_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['sender_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
        )
        # 创建索引以加快查询速度
        op.create_index('idx_notifications_recipient_id', 'notifications', ['recipient_id'])
        op.create_index('idx_notifications_is_read', 'notifications', ['is_read'])
        op.create_index('idx_notifications_created_at', 'notifications', ['created_at'])


def downgrade():
    op.drop_index('idx_notifications_created_at', table_name='notifications')
    op.drop_index('idx_notifications_is_read', table_name='notifications')
    op.drop_index('idx_notifications_recipient_id', table_name='notifications')
    op.drop_table('notifications')
