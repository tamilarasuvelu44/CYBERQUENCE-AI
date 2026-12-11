"""enable row level security for direct Supabase access

Revision ID: 0004
Revises: 0003
"""
import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

TABLES = (
    "users",
    "consent_records",
    "analyses",
    "audit_events",
    "entities",
    "analysis_entities",
    "trusted_contacts",
    "dismissed_links",
)


def upgrade() -> None:
    bind = op.get_bind()
    if not bind.dialect.name == "postgresql":
        return

    for table in TABLES:
        op.execute(sa.text(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY'))
        op.execute(
            sa.text(
                f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY'
            )
        )


def downgrade() -> None:
    bind = op.get_bind()
    if not bind.dialect.name == "postgresql":
        return

    for table in TABLES:
        op.execute(sa.text(f'ALTER TABLE "{table}" DISABLE ROW LEVEL SECURITY'))
