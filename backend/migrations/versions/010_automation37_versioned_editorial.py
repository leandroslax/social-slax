"""automation37_versioned_editorial"""

from alembic import op
import sqlalchemy as sa


revision = "010_automation37"
down_revision = "009_production35"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "automation37_policy",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("paused", sa.Boolean(), nullable=False),
        sa.Column("hour", sa.Integer(), nullable=False),
        sa.Column("minute", sa.Integer(), nullable=False),
        sa.Column("daily_limit", sa.Integer(), nullable=False),
        sa.Column("auto_authorized_by", sa.String(length=36), nullable=True),
        sa.Column("collect_enabled", sa.Boolean(), nullable=False),
        sa.Column("tts_authorized", sa.Boolean(), nullable=False),
        sa.Column("configured_by", sa.String(length=36), nullable=True),
        sa.ForeignKeyConstraint(
            ["auto_authorized_by"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["configured_by"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "automation37_decisions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("script_id", sa.String(length=36), nullable=False),
        sa.Column("job_id", sa.String(length=36), nullable=True),
        sa.Column("stage", sa.String(length=16), nullable=False),
        sa.Column("action", sa.String(length=24), nullable=False),
        sa.Column("binding", sa.String(length=64), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=False),
        sa.Column("notes", sa.String(length=2000), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["actor_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["job_id"],
            ["av35_demo_jobs.id"],
        ),
        sa.ForeignKeyConstraint(
            ["script_id"],
            ["av35_script_versions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_automation37_decisions_script_id"),
        "automation37_decisions",
        ["script_id"],
        unique=False,
    )
    op.create_table(
        "automation37_runs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=False),
        sa.Column("request_key", sa.String(length=80), nullable=False),
        sa.Column("research_job_id", sa.String(length=36), nullable=True),
        sa.Column("request_hash", sa.String(length=64), nullable=False),
        sa.Column("day", sa.String(length=10), nullable=False),
        sa.Column("state", sa.String(length=32), nullable=False),
        sa.Column("production_id", sa.String(length=36), nullable=True),
        sa.Column("script_id", sa.String(length=36), nullable=True),
        sa.Column("job_id", sa.String(length=36), nullable=True),
        sa.Column("events", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["research_job_id"],
            ["research_jobs.id"],
        ),
        sa.ForeignKeyConstraint(
            ["actor_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["job_id"],
            ["av35_demo_jobs.id"],
        ),
        sa.ForeignKeyConstraint(
            ["production_id"],
            ["video_productions.id"],
        ),
        sa.ForeignKeyConstraint(
            ["script_id"],
            ["av35_script_versions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("actor_id", "request_key"),
    )
    op.create_index(
        op.f("ix_automation37_runs_day"), "automation37_runs", ["day"], unique=False
    )


def downgrade():
    raise RuntimeError(
        "Downgrade destrutivo bloqueado; restaure backup validado com autorização."
    )
