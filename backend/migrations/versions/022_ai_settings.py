"""Phase AI selector: owner-scoped engine choice and encrypted custom key."""

from alembic import op
import sqlalchemy as sa

revision = "022_ai_settings"
down_revision = "021_public_registration"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "ai_settings",
        sa.Column("id", sa.String(20), primary_key=True),
        sa.Column("engine", sa.String(20), nullable=False, server_default="alibaba"),
        sa.Column("custom_base_url", sa.String(300), nullable=False, server_default=""),
        sa.Column("custom_model", sa.String(120), nullable=False, server_default=""),
        sa.Column("custom_key", sa.Text(), nullable=False, server_default=""),
        sa.Column("updated_by", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    raise RuntimeError("Downgrade destrutivo bloqueado; restore somente com autorização e ensaio.")
