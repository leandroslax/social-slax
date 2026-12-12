"""Framing mode for long cuts."""

from alembic import op
import sqlalchemy as sa

revision = "029_longcuts_fit"
down_revision = "028_longcuts_source"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("long_videos", sa.Column("fit_mode", sa.String(10), nullable=False, server_default="crop"))


def downgrade():
    raise RuntimeError("Downgrade destrutivo bloqueado; restore somente com autorização e ensaio.")
