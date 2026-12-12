"""Link feed rows to publish jobs."""

from alembic import op
import sqlalchemy as sa

revision = "031_feed_job"
down_revision = "030_feeds"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("scheduled_feeds", sa.Column("job_id", sa.String(36), nullable=False, server_default=""))


def downgrade():
    raise RuntimeError("Downgrade destrutivo bloqueado; restore somente com autorização e ensaio.")
