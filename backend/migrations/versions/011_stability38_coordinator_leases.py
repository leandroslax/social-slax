"""Add coordinator fencing and bounded collection recovery; preserve all 010 rows."""

from alembic import op
import sqlalchemy as sa

revision = "011_stability38"
down_revision = "010_automation37"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "automation37_runs",
        sa.Column(
            "coordinator_lease", sa.Integer(), nullable=False, server_default="0"
        ),
    )
    op.add_column(
        "automation37_runs",
        sa.Column("coordinator_lease_until", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "automation37_runs",
        sa.Column(
            "collection_attempts", sa.Integer(), nullable=False, server_default="0"
        ),
    )


def downgrade():
    raise RuntimeError(
        "Downgrade destrutivo bloqueado; restore somente com autorização e ensaio."
    )
