"""Progress tracking for long video cutting."""

from alembic import op
import sqlalchemy as sa

revision = "027_longcuts_progress"
down_revision = "026_longcuts_speech"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("long_videos", sa.Column("stage", sa.String(30), nullable=False, server_default=""))
    op.add_column("long_videos", sa.Column("progress", sa.Integer(), nullable=False, server_default="0"))


def downgrade():
    raise RuntimeError("Downgrade destrutivo bloqueado; restore somente com autorização e ensaio.")
