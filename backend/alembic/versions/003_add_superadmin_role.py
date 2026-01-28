"""Add superadmin role to UserRole enum

Revision ID: 003_add_superadmin_role
Revises: 002_add_user_verification_fields
Create Date: 2026-01-27

"""
from alembic import op

# revision identifiers, used by Alembic.
revision = '003_add_superadmin_role'
down_revision = '002_add_user_verification_fields'
branch_labels = None
depends_on = None


def upgrade():
    """Add SUPERADMIN value to UserRole enum."""
    # PostgreSQL requires a special command to add enum values
    # Note: Using uppercase to match existing ADMIN and MEMBER values
    op.execute("ALTER TYPE userrole ADD VALUE IF NOT EXISTS 'SUPERADMIN'")


def downgrade():
    """Remove SUPERADMIN value from UserRole enum.

    Note: PostgreSQL doesn't support removing enum values directly.
    You would need to recreate the enum type if you need to remove a value.
    """
    pass
