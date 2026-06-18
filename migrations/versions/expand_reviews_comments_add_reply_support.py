"""Add review and comment reply support

Revision ID: expand_reviews_comments
Revises: 3a69fc115902
Create Date: 2025-05-26

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect as sa_inspect


# revision identifiers, used by Alembic.
revision = 'expand_reviews_comments'
down_revision = '3a69fc115902'
branch_labels = None
depends_on = None


def upgrade():
    # 扩展 reviews 表，添加评论回复功能
    # 检查列是否已存在
    connection = op.get_bind()
    inspector = sa_inspect(connection)
    table_names = set(inspector.get_table_names())

    if 'reviews' in table_names:
        reviews_columns = [col['name'] for col in inspector.get_columns('reviews')]

        if 'parent_review_id' not in reviews_columns:
            op.add_column('reviews', sa.Column('parent_review_id', sa.Integer(), nullable=True))
        if 'is_landlord_reply' not in reviews_columns:
            op.add_column('reviews', sa.Column('is_landlord_reply', sa.Boolean(), nullable=False, server_default=sa.false()))

        # 创建外键（如果尚不存在）
        try:
            op.create_foreign_key('fk_reviews_parent_review_id', 'reviews', 'reviews', ['parent_review_id'], ['id'])
        except Exception:
            pass
    
    # 扩展 comments 表，添加评论回复功能
    if 'comments' in table_names:
        comments_columns = [col['name'] for col in inspector.get_columns('comments')]

        if 'parent_comment_id' not in comments_columns:
            op.add_column('comments', sa.Column('parent_comment_id', sa.Integer(), nullable=True))

        # 创建外键（如果尚不存在）
        try:
            op.create_foreign_key('fk_comments_parent_comment_id', 'comments', 'comments', ['parent_comment_id'], ['id'])
        except Exception:
            pass


def downgrade():
    connection = op.get_bind()
    inspector = sa_inspect(connection)
    table_names = set(inspector.get_table_names())

    if 'comments' in table_names:
        try:
            op.drop_constraint('fk_comments_parent_comment_id', 'comments', type_='foreignkey')
        except Exception:
            pass
        comment_cols = [col['name'] for col in inspector.get_columns('comments')]
        if 'parent_comment_id' in comment_cols:
            op.drop_column('comments', 'parent_comment_id')

    if 'reviews' in table_names:
        try:
            op.drop_constraint('fk_reviews_parent_review_id', 'reviews', type_='foreignkey')
        except Exception:
            pass
        review_cols = [col['name'] for col in inspector.get_columns('reviews')]
        if 'is_landlord_reply' in review_cols:
            op.drop_column('reviews', 'is_landlord_reply')
        if 'parent_review_id' in review_cols:
            op.drop_column('reviews', 'parent_review_id')
