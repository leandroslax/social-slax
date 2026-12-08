"""Add isolated generation preparation, scene cache, consent and monthly simulation budgets."""

from alembic import op
import sqlalchemy as sa

revision = "006_generation"
down_revision = "005_editorial"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "av_simulation_budget_months",
        sa.Column("month", sa.String(7), primary_key=True),
        sa.Column("reserved", sa.BigInteger(), nullable=False),
        sa.Column("consumed", sa.BigInteger(), nullable=False),
    )
    op.add_column(
        "av_simulation_reservations", sa.Column("month", sa.String(7), nullable=True)
    )
    with op.batch_alter_table("av_simulation_reservations") as batch:
        batch.create_foreign_key(
            "fk_simulation_month", "av_simulation_budget_months", ["month"], ["month"]
        )
    op.create_table(
        "av_generation_consents",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "plan_id", sa.String(36), sa.ForeignKey("av_scene_plans.id"), nullable=False
        ),
        sa.Column(
            "reviewer_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column("quote_hash", sa.String(64), nullable=False),
        sa.Column("mode", sa.String(20), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_av_generation_consents_plan_id", "av_generation_consents", ["plan_id"]
    )
    op.create_table(
        "av_scene_artifacts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "production_id",
            sa.String(36),
            sa.ForeignKey("video_productions.id"),
            nullable=False,
        ),
        sa.Column("cache_key", sa.String(64), nullable=False, unique=True),
        sa.Column("scene_id", sa.String(40), nullable=False),
        sa.Column("provider", sa.String(80), nullable=False),
        sa.Column("content", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_av_scene_artifacts_production_id", "av_scene_artifacts", ["production_id"]
    )


def downgrade():
    raise RuntimeError(
        "Destructive downgrade disabled; retain additive data and roll back application images."
    )
