"""Preserve complete collected records and their provenance.

Revision ID: 0002_founder_sources
Revises: 0001_mvp
"""
from alembic import op
import sqlalchemy as sa


revision = "0002_founder_sources"
down_revision = "0001_mvp"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "founder_sources",
        sa.Column("snapshot_hash", sa.String(64), sa.ForeignKey("import_runs.snapshot_hash"), primary_key=True),
        sa.Column("founder_id", sa.String(36), sa.ForeignKey("founders.id"), primary_key=True),
        sa.Column("record_id", sa.String(100), nullable=False),
        sa.Column("source_url", sa.String(500), nullable=False),
        sa.Column("discovery_url", sa.String(500), nullable=True),
        sa.Column("retrieved_at", sa.String(60), nullable=False),
        sa.Column("verification_status", sa.String(100), nullable=False),
        sa.Column("raw_record", sa.JSON(), nullable=False),
    )


def downgrade():
    op.drop_table("founder_sources")
