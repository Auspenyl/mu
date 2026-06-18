"""add public ids for users and listings

Revision ID: e6f7a8b9c0d1
Revises: d4e5f6a7b8c9
Create Date: 2026-05-30 16:25:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'e6f7a8b9c0d1'
down_revision = 'd4e5f6a7b8c9'
branch_labels = None
depends_on = None

USER_ROLE_PREFIXES = {
    'landlord': '2026531',
    'tenant': '2028406',
    'admin': '2020000',
}


def _role_prefix(role):
    return USER_ROLE_PREFIXES.get(role or '', '2020000')


def upgrade():
    op.add_column('users', sa.Column('public_id', sa.String(length=32), nullable=True))
    op.add_column('listings', sa.Column('public_id', sa.String(length=32), nullable=True))

    conn = op.get_bind()

    users = conn.execute(sa.text('SELECT id, role FROM users ORDER BY id')).mappings().all()
    next_by_prefix = {}
    for row in users:
        prefix = _role_prefix(row['role'])
        next_by_prefix[prefix] = next_by_prefix.get(prefix, 0) + 1
        public_id = f"{prefix}{next_by_prefix[prefix]:03d}"
        conn.execute(sa.text('UPDATE users SET public_id = :public_id WHERE id = :id'), {'public_id': public_id, 'id': row['id']})

    listing_rows = conn.execute(sa.text('SELECT id, landlord_id FROM listings ORDER BY id')).mappings().all()
    landlord_map = dict(conn.execute(sa.text('SELECT id, public_id FROM users WHERE public_id IS NOT NULL')).all())
    next_by_landlord = {}
    for row in listing_rows:
        landlord_public_id = landlord_map.get(row['landlord_id'])
        if not landlord_public_id:
            raise RuntimeError(f"无法为房源 {row['id']} 生成长ID：找不到房东长ID")
        next_by_landlord[landlord_public_id] = next_by_landlord.get(landlord_public_id, 0) + 1
        public_id = f"{landlord_public_id}-{next_by_landlord[landlord_public_id]}"
        conn.execute(sa.text('UPDATE listings SET public_id = :public_id WHERE id = :id'), {'public_id': public_id, 'id': row['id']})

    op.alter_column('users', 'public_id', existing_type=sa.String(length=32), nullable=False)
    op.alter_column('listings', 'public_id', existing_type=sa.String(length=32), nullable=False)
    op.create_unique_constraint('uq_users_public_id', 'users', ['public_id'])
    op.create_unique_constraint('uq_listings_public_id', 'listings', ['public_id'])


def downgrade():
    op.drop_constraint('uq_listings_public_id', 'listings', type_='unique')
    op.drop_constraint('uq_users_public_id', 'users', type_='unique')
    op.drop_column('listings', 'public_id')
    op.drop_column('users', 'public_id')
