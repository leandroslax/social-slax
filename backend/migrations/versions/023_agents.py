"""Phase agents: role-based AI runs with human approval."""

from alembic import op
import sqlalchemy as sa

revision = "023_agents"
down_revision = "022_ai_settings"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "agent_runs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("role", sa.String(30), nullable=False),
        sa.Column("task", sa.Text(), nullable=False, server_default=""),
        sa.Column("context", sa.Text(), nullable=False, server_default=""),
        sa.Column("output", sa.JSON(), nullable=False),
        sa.Column("engine", sa.String(60), nullable=False, server_default=""),
        sa.Column("status", sa.String(20), nullable=False, server_default="done"),
        sa.Column("error", sa.Text(), nullable=False, server_default=""),
        sa.Column("cost_micro_usd", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_by", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_agent_runs_role", "agent_runs", ["role"])
    op.create_index("ix_agent_runs_status", "agent_runs", ["status"])


def downgrade():
    raise RuntimeError("Downgrade destrutivo bloqueado; restore somente com autorização e ensaio.")
