"""Restore the user role column for admin authorization."""

from alembic import op
import sqlalchemy as sa

revision = '61e10c94d2b7'
down_revision = 'e63b464bd77b'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('users', sa.Column(
        "role", sa.String(length=20), nullable=False, server_default="user"
    ))


def downgrade():
    with op.batch_alter_table('users') as batch_op:
        batch_op.drop_column("role")
