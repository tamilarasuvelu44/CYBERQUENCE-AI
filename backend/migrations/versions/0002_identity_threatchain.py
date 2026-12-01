"""entities, analysis_entities, trusted_contacts (IdentityGraph / ThreatChain)

Revision ID: 0002
Revises: 0001
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "entities",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("type", sa.String(20), nullable=False),
        sa.Column("value", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "type", "value", name="uq_entity_user_type_value"),
    )
    op.create_index("ix_entities_user_id", "entities", ["user_id"])
    op.create_table(
        "analysis_entities",
        sa.Column("analysis_id", sa.String(36), sa.ForeignKey("analyses.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("entity_id", sa.String(36), sa.ForeignKey("entities.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("snippet", sa.String(160), nullable=False, server_default=""),
    )
    op.create_index("ix_analysis_entities_entity_id", "analysis_entities", ["entity_id"])
    op.create_table(
        "trusted_contacts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("org", sa.String(80), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("value", sa.String(255), nullable=False),
        sa.Column("note", sa.String(200), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_trusted_contacts_user_id", "trusted_contacts", ["user_id"])


def downgrade() -> None:
    for t in ("trusted_contacts", "analysis_entities", "entities"):
        op.drop_table(t)
