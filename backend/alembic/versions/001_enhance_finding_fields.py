"""Enhance finding fields for real-time details

Revision ID: 001_enhance_finding_fields
Revises:
Create Date: 2026-01-24

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001_enhance_finding_fields'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    """Add new fields to findings table for enhanced real-time details."""
    # Add new columns
    op.add_column('findings', sa.Column('technical_details', sa.Text(), nullable=True))
    op.add_column('findings', sa.Column('cwe_id', sa.String(length=20), nullable=True))
    op.add_column('findings', sa.Column('owasp_category', sa.String(length=100), nullable=True))
    op.add_column('findings', sa.Column('references', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('findings', sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True))


def downgrade():
    """Remove enhanced finding fields."""
    op.drop_column('findings', 'updated_at')
    op.drop_column('findings', 'references')
    op.drop_column('findings', 'owasp_category')
    op.drop_column('findings', 'cwe_id')
    op.drop_column('findings', 'technical_details')
