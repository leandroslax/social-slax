"""Add social connections, OAuth attempts and simulated publications (Phase 4.0).

Additive tables only. No credential is created and no external call is made.
"""

from alembic import op
import sqlalchemy as sa

revision = "013_social40_connections"
down_revision = "012_videoapi39"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "social_connections",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("platform", sa.String(20), nullable=False),
        sa.Column(
            "account_label", sa.String(100), nullable=False, server_default=""
        ),
        sa.Column(
            "status", sa.String(30), nullable=False, server_default="not_configured"
        ),
        sa.Column("scopes", sa.JSON(), nullable=False),
        sa.Column("token_ciphertext", sa.Text(), nullable=True),
        sa.Column("generation", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.String(120), nullable=True),
        sa.Column(
            "updated_by",
            sa.String(36),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_social_connections_platform",
        "social_connections",
        ["platform"],
        unique=True,
    )

    op.create_table(
        "social_oauth_attempts",
        sa.Column("state_hash", sa.String(64), primary_key=True),
        sa.Column(
            "actor_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("platform", sa.String(20), nullable=False),
        sa.Column("consumed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "social_publications",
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
            sa.ForeignKey("social_connections.id"),
            nullable=False,
        ),
        sa.Column("platform", sa.String(20), nullable=False),
        sa.Column("key", sa.String(80), nullable=False),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("caption", sa.Text(), nullable=False),
        sa.Column("media_ref", sa.String(300), nullable=False),
        sa.Column("rights", sa.String(20), nullable=False),
        sa.Column(
            "rights_evidence", sa.String(300), nullable=False, server_default=""
        ),
        sa.Column("state", sa.String(24), nullable=False, server_default="ready"),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("receipt", sa.JSON(), nullable=False),
        sa.Column("error", sa.String(120), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "actor_id", "key", name="uq_social_publication_actor_key"
        ),
    )
    op.create_index(
        "ix_social_publications_platform", "social_publications", ["platform"]
    )
    op.create_index("ix_social_publications_state", "social_publications", ["state"])


def downgrade():
    raise RuntimeError(
        "Downgrade destrutivo bloqueado; restore somente com autorização e ensaio."
    )
