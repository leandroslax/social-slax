"""Phase 4.8: reshare sources and render jobs."""

from alembic import op
import sqlalchemy as sa

revision = "017_reshare48_pipeline"
down_revision = "016_viral47_intelligence"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "reshare_sources",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False, server_default=""),
        sa.Column("origin", sa.String(20), nullable=False, server_default="upload"),
        sa.Column("url", sa.String(500), nullable=False, server_default=""),
        sa.Column("author", sa.String(160), nullable=False, server_default=""),
        sa.Column("license", sa.String(80), nullable=False, server_default=""),
        sa.Column("evidence", sa.Text(), nullable=False, server_default=""),
        sa.Column("rights_class", sa.String(40), nullable=False, server_default="third_party_unauthorized"),
        sa.Column("rights_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("mode", sa.String(10), nullable=False, server_default="mock"),
        sa.Column("path", sa.String(500), nullable=False, server_default=""),
        sa.Column("sha256", sa.String(64), nullable=False, server_default=""),
        sa.Column("bytes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("duration", sa.Float(), nullable=False, server_default="0"),
        sa.Column("width", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("height", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("theme", sa.String(80), nullable=False, server_default=""),
        sa.Column("caption", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_by", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "reshare_jobs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("source_id", sa.String(36), sa.ForeignKey("reshare_sources.id", ondelete="CASCADE"), nullable=False),
        sa.Column("template", sa.String(20), nullable=False, server_default="reels"),
        sa.Column("config", sa.JSON(), nullable=False),
        sa.Column("editorial", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="queued"),
        sa.Column("progress", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("output_path", sa.String(500), nullable=False, server_default=""),
        sa.Column("preview_path", sa.String(500), nullable=False, server_default=""),
        sa.Column("error", sa.Text(), nullable=False, server_default=""),
        sa.Column("state", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("engine", sa.String(30), nullable=False, server_default=""),
        sa.Column("created_by", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("approved_by", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_reshare_jobs_source_id", "reshare_jobs", ["source_id"])
    op.create_index("ix_reshare_jobs_status", "reshare_jobs", ["status"])
    op.create_index("ix_reshare_jobs_state", "reshare_jobs", ["state"])


def downgrade():
    raise RuntimeError("Downgrade destrutivo bloqueado; restore somente com autorização e ensaio.")
