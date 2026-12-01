"""dismissed_links (manual review of ThreatChain suggestions)

Revision ID: 0003
Revises: 0002
"""
import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "dismissed_links",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("a_id", sa.String(36), nullable=False),
        sa.Column("b_id", sa.String(36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "a_id", "b_id", name="uq_dismissed_pair"),
    )
    op.create_index("ix_dismissed_links_user_id", "dismissed_links", ["user_id"])


def downgrade() -> None:
    op.drop_table("dismissed_links")
