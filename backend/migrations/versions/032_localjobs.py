"""Local agent jobs."""

from alembic import op
import sqlalchemy as sa

revision = "032_localjobs"
down_revision = "031_feed_job"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "local_jobs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("url", sa.String(500), nullable=False, server_default=""),
        sa.Column("title", sa.String(200), nullable=False, server_default=""),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("error", sa.Text(), nullable=False, server_default=""),
        sa.Column("source_id", sa.String(36), nullable=False, server_default=""),
        sa.Column("video_id", sa.String(36), nullable=False, server_default=""),
        sa.Column("publish", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("watermark", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("captions", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("orientation", sa.String(12), nullable=False, server_default="vertical"),
        sa.Column("fit", sa.String(10), nullable=False, server_default="crop"),
        sa.Column("text", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_by", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_local_jobs_status", "local_jobs", ["status"])


def downgrade():
    raise RuntimeError("Downgrade destrutivo bloqueado; restore somente com autorização e ensaio.")
