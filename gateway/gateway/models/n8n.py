"""Read-only n8n account and its owner-selected workflow inventory."""

import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from gateway.db.base import Base


class N8nAccount(Base):
    __tablename__ = "n8n_accounts"
    owner_id: Mapped[str] = mapped_column(
        sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    organization_id: Mapped[str] = mapped_column(
        sa.ForeignKey("organizations.id", ondelete="CASCADE"), primary_key=True
    )
    url: Mapped[str] = mapped_column(sa.String(512))
    encrypted_key: Mapped[dict] = mapped_column(sa.JSON)
    workflows: Mapped[list[dict]] = mapped_column(sa.JSON)
    managed: Mapped[dict[str, str | None]] = mapped_column(sa.JSON, default=dict)
    synced_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True))
    revision: Mapped[str] = mapped_column(sa.String(36))
    __mapper_args__ = {
        "version_id_col": revision,
        "version_id_generator": lambda _: str(uuid.uuid4()),
    }
