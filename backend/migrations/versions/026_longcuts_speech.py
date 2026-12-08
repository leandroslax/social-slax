"""Speech-aware cuts and captions."""

from alembic import op
import sqlalchemy as sa

revision = "026_longcuts_speech"
down_revision = "025_longcuts_scenes"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("long_videos", sa.Column("speech_aware", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("long_videos", sa.Column("captions", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade():
    raise RuntimeError("Downgrade destrutivo bloqueado; restore somente com autorização e ensaio.")
