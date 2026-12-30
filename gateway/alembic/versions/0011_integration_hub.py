"""Identify registered clients and record successful contact per token."""

import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("agents", sa.Column("integration_source", sa.String(24), nullable=True))
    op.add_column(
        "agent_tokens", sa.Column("checked_at", sa.DateTime(timezone=True), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("agent_tokens", "checked_at")
    op.drop_column("agents", "integration_source")
