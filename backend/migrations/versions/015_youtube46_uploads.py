"""Phase 4.6: YouTube connection, OAuth attempts and simulated uploads."""

from alembic import op
import sqlalchemy as sa

revision = "015_youtube46_uploads"
down_revision = "014_videoapi44_cost_review"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "youtube_connections",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("channel_name", sa.String(100), nullable=False, server_default=""),
        sa.Column("channel_handle", sa.String(100), nullable=False, server_default=""),
        sa.Column("status", sa.String(30), nullable=False, server_default="not_configured"),
        sa.Column("scopes", sa.JSON(), nullable=False),
        sa.Column("token_ciphertext", sa.Text(), nullable=True),
        sa.Column("generation", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_by", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "youtube_oauth_attempts",
        sa.Column("state_hash", sa.String(64), primary_key=True),
        sa.Column(
            "actor_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("consumed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "youtube_uploads",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "actor_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "connection_id",
            sa.String(36),
            sa.ForeignKey("youtube_connections.id"),
            nullable=False,
        ),
        sa.Column("key", sa.String(80), nullable=False),
        sa.Column("title", sa.String(100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("video_ref", sa.String(300), nullable=False),
        sa.Column("state", sa.String(24), nullable=False, server_default="prepared"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("receipt", sa.JSON(), nullable=False),
        sa.Column("error", sa.String(120), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("actor_id", "key", name="uq_youtube_upload_actor_key"),
    )
    op.create_index("ix_youtube_uploads_state", "youtube_uploads", ["state"])


def downgrade():
    raise RuntimeError(
        "Downgrade destrutivo bloqueado; restore somente com autorização e ensaio."
    )
