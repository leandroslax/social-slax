"""Phase 4.4: real cost, human review and per-generation audit for video API.

Uses batch mode so the additive columns also work on SQLite test databases.
"""

from alembic import op
import sqlalchemy as sa

revision = "014_videoapi44_cost_review"
down_revision = "013_social40_connections"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table(
        "videoapi_generations",
        naming_convention={
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"
        },
    ) as batch:
        batch.add_column(sa.Column("actual_micro_usd", sa.Integer(), nullable=True))
        batch.add_column(
            sa.Column(
                "cost_source", sa.String(20), nullable=False, server_default="estimate"
            )
        )
        batch.add_column(
            sa.Column(
                "review_state", sa.String(20), nullable=False, server_default="pending"
            )
        )
        batch.add_column(
            sa.Column(
                "reviewed_by",
                sa.String(36),
                sa.ForeignKey("users.id", name="fk_videoapi_generations_reviewed_by_users"),
                nullable=True,
            )
        )
        batch.add_column(
            sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch.add_column(sa.Column("review_notes", sa.String(500), nullable=True))


def downgrade():
    raise RuntimeError(
        "Downgrade destrutivo bloqueado; restore somente com autorização e ensaio."
    )
