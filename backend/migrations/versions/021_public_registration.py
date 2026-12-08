"""Public registration with verified email and private profiles."""
from alembic import op
import sqlalchemy as sa
revision='021_public_registration'
down_revision='020_editor_conversations'
branch_labels=None
depends_on=None

def upgrade():
    op.add_column('account18_identities',sa.Column('email_verified_at',sa.DateTime(timezone=True),nullable=True))
    op.create_table('account18_registrations',
      sa.Column('id',sa.String(36),primary_key=True),sa.Column('email',sa.String(254),nullable=False),sa.Column('name',sa.String(100),nullable=False),sa.Column('password_hash',sa.Text(),nullable=False),sa.Column('token_hash',sa.String(64),nullable=False),sa.Column('state',sa.String(24),nullable=False),sa.Column('expires_at',sa.DateTime(timezone=True),nullable=False),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),sa.Column('sent_at',sa.DateTime(timezone=True),nullable=True),sa.Column('confirmed_at',sa.DateTime(timezone=True),nullable=True),sa.Column('identity_id',sa.String(36),nullable=True),sa.Column('workspace_id',sa.String(36),nullable=True),sa.Column('lease_until',sa.DateTime(timezone=True),nullable=True),sa.Column('attempts',sa.Integer(),nullable=False),sa.Column('error_code',sa.String(64),nullable=False))
    op.create_index('ix_account18_registrations_email','account18_registrations',['email'],unique=True)
    op.create_index('ix_account18_registrations_token_hash','account18_registrations',['token_hash'],unique=True)
    op.create_index('ix_account18_registrations_state','account18_registrations',['state'])
def downgrade():
    op.drop_table('account18_registrations');op.drop_column('account18_identities','email_verified_at')
