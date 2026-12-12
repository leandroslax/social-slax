"""Scheduled ingestion feeds."""

from alembic import op
import sqlalchemy as sa

revision = "030_feeds"
down_revision = "029_longcuts_fit"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "scheduled_feeds",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False, server_default=""),
        sa.Column("url", sa.String(500), nullable=False, server_default=""),
        sa.Column("platform", sa.String(20), nullable=False, server_default="x"),
        sa.Column("interval_minutes", sa.Integer(), nullable=False, server_default="360"),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("publish", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("watermark", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("captions", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("orientation", sa.String(12), nullable=False, server_default="vertical"),
        sa.Column("fit", sa.String(10), nullable=False, server_default="crop"),
        sa.Column("text", sa.Text(), nullable=False, server_default=""),
        sa.Column("last_run_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_state", sa.String(20), nullable=False, server_default=""),
        sa.Column("last_error", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_by", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    raise RuntimeError("Downgrade destrutivo bloqueado; restore somente com autorização e ensaio.")
