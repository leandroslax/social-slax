"""Store origin URL for imported long videos."""

from alembic import op
import sqlalchemy as sa

revision = "028_longcuts_source"
down_revision = "027_longcuts_progress"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("long_videos", sa.Column("source_url", sa.String(500), nullable=False, server_default=""))


def downgrade():
    raise RuntimeError("Downgrade destrutivo bloqueado; restore somente com autorização e ensaio.")
