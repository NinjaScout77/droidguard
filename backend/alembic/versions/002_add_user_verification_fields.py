"""Add user verification fields

Revision ID: 002_add_user_verification_fields
Revises: 001_enhance_finding_fields
Create Date: 2026-01-27

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '002_add_user_verification_fields'
down_revision = '001_enhance_finding_fields'
branch_labels = None
depends_on = None


def upgrade():
    """Add is_verified and password_changed_at columns to users table."""
    op.add_column('users', sa.Column('is_verified', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('users', sa.Column('password_changed_at', sa.DateTime(timezone=True), nullable=True))


def downgrade():
    """Remove user verification fields."""
    op.drop_column('users', 'password_changed_at')
    op.drop_column('users', 'is_verified')
