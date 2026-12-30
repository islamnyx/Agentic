"""Owner-scoped n8n account discovery and tracked workflow IDs."""

import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "n8n_accounts",
        sa.Column(
            "owner_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "organization_id",
            sa.String(36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("url", sa.String(512), nullable=False),
        sa.Column("encrypted_key", sa.JSON, nullable=False),
        sa.Column("workflows", sa.JSON, nullable=False),
        sa.Column("managed", sa.JSON, nullable=False),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revision", sa.String(36), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("n8n_accounts")
