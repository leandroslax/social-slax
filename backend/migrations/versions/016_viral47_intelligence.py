"""Phase 4.7: viral candidates, observations, rights and recommendations."""

from alembic import op
import sqlalchemy as sa

revision = "016_viral47_intelligence"
down_revision = "015_youtube46_uploads"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "viral_candidates",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("platform", sa.String(20), nullable=False, server_default="instagram"),
        sa.Column("url", sa.String(500), nullable=False, unique=True),
        sa.Column("author", sa.String(120), nullable=False, server_default=""),
        sa.Column("caption", sa.Text(), nullable=False, server_default=""),
        sa.Column("hashtags", sa.JSON(), nullable=False),
        sa.Column("audio_name", sa.String(160), nullable=False, server_default=""),
        sa.Column("audio_creator", sa.String(120), nullable=False, server_default=""),
        sa.Column("theme", sa.String(80), nullable=False, server_default=""),
        sa.Column("origin", sa.String(20), nullable=False, server_default="third_party"),
        sa.Column("mode", sa.String(10), nullable=False, server_default="mock"),
        sa.Column("metrics", sa.JSON(), nullable=False),
        sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
    )
    op.create_table(
        "viral_observations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "candidate_id",
            sa.String(36),
            sa.ForeignKey("viral_candidates.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("views", sa.Integer(), nullable=True),
        sa.Column("likes", sa.Integer(), nullable=True),
        sa.Column("comments", sa.Integer(), nullable=True),
        sa.Column("shares", sa.Integer(), nullable=True),
        sa.Column("source", sa.String(10), nullable=False, server_default="mock"),
    )
    op.create_index("ix_viral_observations_candidate_id", "viral_observations", ["candidate_id"])
    op.create_table(
        "viral_rights",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "candidate_id",
            sa.String(36),
            sa.ForeignKey("viral_candidates.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("holder", sa.String(160), nullable=False, server_default=""),
        sa.Column("authorizer", sa.String(160), nullable=False, server_default=""),
        sa.Column("license_type", sa.String(80), nullable=False, server_default=""),
        sa.Column("evidence", sa.Text(), nullable=False, server_default=""),
        sa.Column("valid_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("platforms", sa.JSON(), nullable=False),
        sa.Column("commercial", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("edit_allowed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("updated_by", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_viral_rights_candidate_id", "viral_rights", ["candidate_id"])
    op.create_index("ix_viral_rights_status", "viral_rights", ["status"])
    op.create_table(
        "viral_recommendations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "candidate_id",
            sa.String(36),
            sa.ForeignKey("viral_candidates.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("platform", sa.String(20), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False, server_default=""),
        sa.Column("format", sa.String(80), nullable=False, server_default=""),
        sa.Column("duration", sa.String(40), nullable=False, server_default=""),
        sa.Column("title", sa.String(200), nullable=False, server_default=""),
        sa.Column("caption", sa.Text(), nullable=False, server_default=""),
        sa.Column("hashtags", sa.JSON(), nullable=False),
        sa.Column("state", sa.String(20), nullable=False, server_default="suggested"),
        sa.Column("approved_by", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("candidate_id", "platform", name="uq_viral_recommendation_candidate_platform"),
    )
    op.create_index("ix_viral_recommendations_candidate_id", "viral_recommendations", ["candidate_id"])
    op.create_index("ix_viral_recommendations_state", "viral_recommendations", ["state"])


def downgrade():
    raise RuntimeError(
        "Downgrade destrutivo bloqueado; restore somente com autorização e ensaio."
    )
