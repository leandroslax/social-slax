"""Add provider-independent video generation requests (Phase 3.9).

Additive table only; no existing row or column is changed.
"""

from alembic import op
import sqlalchemy as sa

revision = "012_videoapi39"
down_revision = "011_stability38"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "videoapi_generations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "actor_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("provider", sa.String(40), nullable=False),
        sa.Column("key", sa.String(80), nullable=False),
        sa.Column("day", sa.String(10), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="queued"),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("duration", sa.Integer(), nullable=False),
        sa.Column("aspect", sa.String(8), nullable=False, server_default="9:16"),
        sa.Column("rights", sa.String(20), nullable=False),
        sa.Column(
            "rights_evidence", sa.String(300), nullable=False, server_default=""
        ),
        sa.Column("script_id", sa.String(36), nullable=True),
        sa.Column("request", sa.JSON(), nullable=False),
        sa.Column(
            "estimate_micro_usd", sa.Integer(), nullable=False, server_default="0"
        ),
        sa.Column("external_id", sa.String(100), nullable=True),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("polls", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error", sa.String(120), nullable=True),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "actor_id", "key", name="uq_videoapi_generation_actor_key"
        ),
    )
    op.create_index("ix_videoapi_generations_actor_id", "videoapi_generations", ["actor_id"])
    op.create_index("ix_videoapi_generations_provider", "videoapi_generations", ["provider"])
    op.create_index("ix_videoapi_generations_day", "videoapi_generations", ["day"])
    op.create_index("ix_videoapi_generations_status", "videoapi_generations", ["status"])


def downgrade():
    raise RuntimeError(
        "Downgrade destrutivo bloqueado; restore somente com autorização e ensaio."
    )
