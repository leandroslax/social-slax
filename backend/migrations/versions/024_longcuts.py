"""Phase long cuts: long videos and derived clips."""

from alembic import op
import sqlalchemy as sa

revision = "024_longcuts"
down_revision = "023_agents"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "long_videos",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False, server_default=""),
        sa.Column("path", sa.String(500), nullable=False, server_default=""),
        sa.Column("duration", sa.Float(), nullable=False, server_default="0"),
        sa.Column("width", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("height", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("size", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(20), nullable=False, server_default="uploaded"),
        sa.Column("error", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_by", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "long_clips",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("video_id", sa.String(36), sa.ForeignKey("long_videos.id", ondelete="CASCADE"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("start", sa.Float(), nullable=False, server_default="0"),
        sa.Column("end", sa.Float(), nullable=False, server_default="0"),
        sa.Column("path", sa.String(500), nullable=False, server_default=""),
        sa.Column("preview_path", sa.String(500), nullable=False, server_default=""),
        sa.Column("status", sa.String(20), nullable=False, server_default="queued"),
        sa.Column("error", sa.Text(), nullable=False, server_default=""),
    )
    op.create_index("ix_long_videos_status", "long_videos", ["status"])
    op.create_index("ix_long_clips_video_id", "long_clips", ["video_id"])
    op.create_index("ix_long_clips_status", "long_clips", ["status"])


def downgrade():
    raise RuntimeError("Downgrade destrutivo bloqueado; restore somente com autorização e ensaio.")
