"""align models with database schema

Revision ID: b22b76f566c3
Revises: a11a65d455b2
Create Date: 2026-05-22 14:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


# revision identifiers, used by Alembic.
revision = 'b22b76f566c3'
down_revision = 'a11a65d455b2'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)

    def has_column(table_name, column_name):
        return any(col.get('name') == column_name for col in inspector.get_columns(table_name))

    def has_fk_on_columns(table_name, constrained_columns):
        target = set(constrained_columns)
        for fk in inspector.get_foreign_keys(table_name):
            cols = set(fk.get('constrained_columns') or [])
            if cols == target:
                return True
        return False

    # 修改 listings 表 - 已有字段重命名或添加缺失字段
    if not has_column('listings', 'updated_at'):
        with op.batch_alter_table('listings', schema=None) as batch_op:
            # 添加缺失的 updated_at 字段
            batch_op.add_column(sa.Column('updated_at', sa.DateTime(), nullable=True))
    
    # 修改 news 表 - 添加 landlord_id 外键
    with op.batch_alter_table('news', schema=None) as batch_op:
        if not has_column('news', 'landlord_id'):
            batch_op.add_column(sa.Column('landlord_id', sa.Integer(), nullable=False, server_default='1'))
        if not has_fk_on_columns('news', ['landlord_id']):
            batch_op.create_foreign_key('fk_news_landlord_id', 'users', ['landlord_id'], ['id'])
    
    # 修改 maintenance_requests 表 - 添加缺失字段
    with op.batch_alter_table('maintenance_requests', schema=None) as batch_op:
        if not has_column('maintenance_requests', 'tenant_id'):
            batch_op.add_column(sa.Column('tenant_id', sa.Integer(), nullable=False, server_default='1'))
        if not has_column('maintenance_requests', 'listing_id'):
            batch_op.add_column(sa.Column('listing_id', sa.Integer(), nullable=False, server_default='1'))
        if not has_fk_on_columns('maintenance_requests', ['tenant_id']):
            batch_op.create_foreign_key('fk_maintenance_tenant_id', 'users', ['tenant_id'], ['id'])
        if not has_fk_on_columns('maintenance_requests', ['listing_id']):
            batch_op.create_foreign_key('fk_maintenance_listing_id', 'listings', ['listing_id'], ['id'])
    
    # 修改 complaints 表 - 添加缺失字段
    with op.batch_alter_table('complaints', schema=None) as batch_op:
        if not has_column('complaints', 'target_id'):
            batch_op.add_column(sa.Column('target_id', sa.Integer(), nullable=True))
        if not has_column('complaints', 'complaint_type'):
            batch_op.add_column(sa.Column('complaint_type', sa.String(length=50), nullable=True))


def downgrade():
    bind = op.get_bind()
    inspector = inspect(bind)

    def has_column(table_name, column_name):
        return any(col.get('name') == column_name for col in inspector.get_columns(table_name))

    def fk_names_for_columns(table_name, constrained_columns):
        target = set(constrained_columns)
        names = []
        for fk in inspector.get_foreign_keys(table_name):
            cols = set(fk.get('constrained_columns') or [])
            name = fk.get('name')
            if cols == target and name:
                names.append(name)
        return names

    # 反向修改
    with op.batch_alter_table('complaints', schema=None) as batch_op:
        if has_column('complaints', 'complaint_type'):
            batch_op.drop_column('complaint_type')
        if has_column('complaints', 'target_id'):
            batch_op.drop_column('target_id')
    
    with op.batch_alter_table('maintenance_requests', schema=None) as batch_op:
        for fk_name in fk_names_for_columns('maintenance_requests', ['listing_id']):
            batch_op.drop_constraint(fk_name, type_='foreignkey')
        for fk_name in fk_names_for_columns('maintenance_requests', ['tenant_id']):
            batch_op.drop_constraint(fk_name, type_='foreignkey')
        if has_column('maintenance_requests', 'listing_id'):
            batch_op.drop_column('listing_id')
        if has_column('maintenance_requests', 'tenant_id'):
            batch_op.drop_column('tenant_id')
    
    with op.batch_alter_table('news', schema=None) as batch_op:
        for fk_name in fk_names_for_columns('news', ['landlord_id']):
            batch_op.drop_constraint(fk_name, type_='foreignkey')
        if has_column('news', 'landlord_id'):
            batch_op.drop_column('landlord_id')
    
    with op.batch_alter_table('listings', schema=None) as batch_op:
        if has_column('listings', 'updated_at'):
            batch_op.drop_column('updated_at')
