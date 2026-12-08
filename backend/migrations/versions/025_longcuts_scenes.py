"""Add scene-aware flag to long videos."""

from alembic import op
import sqlalchemy as sa

revision = "025_longcuts_scenes"
down_revision = "024_longcuts"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("long_videos", sa.Column("scene_aware", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade():
    raise RuntimeError("Downgrade destrutivo bloqueado; restore somente com autorização e ensaio.")
