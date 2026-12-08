"""Foundation: identity, editorial workflow, settings and audit trail."""
import sqlalchemy as sa
from alembic import op

revision = '001_foundation'
down_revision = None


def upgrade():
    op.create_table('users',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('email', sa.String(254), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('password_hash', sa.Text(), nullable=False),
        sa.Column('role', sa.String(20), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_users_email', 'users', ['email'], unique=True)
    op.create_table('sessions',
        sa.Column('token_hash', sa.String(64), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_sessions_user_id', 'sessions', ['user_id'])
    op.create_index('ix_sessions_expires_at', 'sessions', ['expires_at'])
    op.create_table('editorial_settings',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('brand_name', sa.String(60), nullable=False),
        sa.Column('editorial_tone', sa.String(500), nullable=False),
        sa.Column('categories', sa.JSON(), nullable=False),
        sa.Column('timezone', sa.String(50), nullable=False),
        sa.Column('autonomous', sa.Boolean(), nullable=False))
    op.execute(sa.text("INSERT INTO editorial_settings VALUES (1, 'SLAX Social', 'Claro, responsável e acessível', '[\"Tecnologia\", \"Brasil\", \"Ciência\", \"Cultura\"]', 'America/Sao_Paulo', false)"))
    op.create_table('briefs',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('title', sa.String(180), nullable=False),
        sa.Column('summary', sa.Text(), nullable=False),
        sa.Column('category', sa.String(60), nullable=False),
        sa.Column('sources', sa.JSON(), nullable=False),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('risk', sa.String(20), nullable=False),
        sa.Column('verification_notes', sa.Text(), nullable=False),
        sa.Column('verified_by', sa.String(36), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('reviewed_by', sa.String(36), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('created_by', sa.String(36), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_briefs_status', 'briefs', ['status'])
    op.create_table('audit_events',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('actor_id', sa.String(36), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('action', sa.String(60), nullable=False),
        sa.Column('target_id', sa.String(100), nullable=True),
        sa.Column('details', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_audit_events_created_at', 'audit_events', ['created_at'])


def downgrade():
    raise RuntimeError('Downgrade destrutivo bloqueado. Restaure um backup validado com autorização.')
