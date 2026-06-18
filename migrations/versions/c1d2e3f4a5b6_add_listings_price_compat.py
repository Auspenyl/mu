"""add listings price compatibility

Revision ID: c1d2e3f4a5b6
Revises: 4becb5f0b430
Create Date: 2026-05-30 16:10:00.000000

"""


# revision identifiers, used by Alembic.
revision = 'c1d2e3f4a5b6'
down_revision = '4becb5f0b430'
branch_labels = None
depends_on = None


def upgrade():
    # 兼容性修订：数据库字段已通过模型映射处理，此迁移保持空操作。
    pass


def downgrade():
    pass