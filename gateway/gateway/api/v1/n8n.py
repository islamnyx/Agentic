"""Owner-scoped discovery. No endpoint on this router writes to n8n."""

import asyncio
import json
import os
from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.exc import StaleDataError

from gateway.api.deps import get_current_user, get_db, tenant_record
from gateway.connectors.n8n import discover, normalize
from gateway.core.audit import AuditService
from gateway.core.config import settings
from gateway.core.crypto import EnvelopeEncryption
from gateway.models import Department, N8nAccount, User

router = APIRouter(prefix="/integrations/n8n")
STALE = "The workspace changed. Refresh the list before saving your selection."


class Connect(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    url: str = Field(min_length=1, max_length=512)
    api_key: SecretStr
    revision: UUID | None = None


class Version(BaseModel):
    revision: UUID


class Selection(Version):
    ids: list[str] = Field(max_length=100100)
    department_id: UUID | None = None


def public(account: N8nAccount | None) -> dict | None:
    if account is None:
        return None
    return {
        "url": account.url,
        "revision": account.revision,
        "synced_at": account.synced_at,
        "workflows": account.workflows,
        "managed": account.managed,
    }


async def load_account(db: AsyncSession, owner: User) -> N8nAccount | None:
    if not owner.organization_id:
        return None
    return await db.get(N8nAccount, (owner.id, owner.organization_id))


async def current(db: AsyncSession, owner: User, revision: UUID) -> N8nAccount:
    account = await load_account(db, owner)
    if account is None or str(revision) != account.revision:
        raise HTTPException(409, STALE)
    return account


async def record(db: AsyncSession, owner: User, action: str, details: dict) -> None:
    try:
        await db.flush()
        await AuditService().append(
            db,
            "n8n." + action,
            actor_type="user",
            actor_id=owner.id,
            resource_type="n8n_account",
            resource_id=owner.id,
            details=details,
        )
    except (StaleDataError, IntegrityError):
        await db.rollback()
        raise HTTPException(409, STALE) from None


def merge(account: N8nAccount, fresh: list[dict]) -> None:
    # Never match by display name. Retain missing selections for explicit removal.
    visible = {row["id"] for row in fresh}
    missing = [
        {**item, "missing": True}
        for item in account.workflows
        if item["id"] in account.managed and item["id"] not in visible
    ]
    account.workflows = fresh + missing
    account.synced_at = datetime.now(UTC)


@router.post("/connect")
async def connect(
    request: Request, owner: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    # Avoid FastAPI's default validation response reflecting secret input.
    try:
        data = Connect.model_validate(await request.json())
    except (ValidationError, ValueError):
        raise HTTPException(422, "Enter your n8n workspace address and API key.") from None
    if not owner.organization_id:
        raise HTTPException(403, "An organization is required.")
    base = normalize(data.url)
    key = data.api_key.get_secret_value().strip()
    if not 1 <= len(key) <= 8192 or not key.isascii() or not key.isprintable() or " " in key:
        raise HTTPException(422, "Copy the API key from n8n and try again.")
    if settings.SECRET_KEY in ("", "dev-secret-change-me") and not (
        os.getenv("VAULT_ADDR") and os.getenv("VAULT_TOKEN")
    ):
        raise HTTPException(
            503,
            "Ask your administrator to configure a private SECRET_KEY before connecting n8n.",
        )
    account = await load_account(db, owner)
    if account:
        if data.revision is None or str(data.revision) != account.revision:
            raise HTTPException(409, STALE)
        if base != account.url:
            raise HTTPException(
                409, "Disconnect your current workspace before changing the address."
            )
    elif data.revision:
        raise HTTPException(409, STALE)
    fresh = await discover(base, key)
    try:
        envelope = await asyncio.to_thread(
            EnvelopeEncryption().encrypt_secret,
            json.dumps([owner.id, owner.organization_id, base, key]),
        )
    except Exception:
        raise HTTPException(
            503, "The key could not be saved. Check the gateway encryption settings."
        ) from None
    if not account:
        account = N8nAccount(
            owner_id=owner.id,
            organization_id=owner.organization_id,
            url=base,
            workflows=[],
            managed={},
        )
        db.add(account)
    account.encrypted_key = envelope
    merge(account, fresh)
    await record(
        db, owner, "key_updated" if data.revision else "connected", {"workflows": len(fresh)}
    )
    return public(account)


@router.post("/refresh")
async def refresh(
    body: Version, owner: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    account = await current(db, owner, body.revision)
    try:
        saved = await asyncio.to_thread(EnvelopeEncryption().decrypt_secret, account.encrypted_key)
        uid, org, base, key = json.loads(saved)
        if (uid, org, base) != (owner.id, owner.organization_id, account.url):
            raise ValueError
    except Exception:
        raise HTTPException(409, "Update your n8n API key to reconnect this workspace.") from None
    fresh = await discover(base, key)
    merge(account, fresh)
    await record(db, owner, "refreshed", {"workflows": len(fresh)})
    return public(account)


@router.post("/selection")
async def select_workflows(
    body: Selection, owner: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    account = await current(db, owner, body.revision)
    department = str(body.department_id) if body.department_id else None
    if department:
        if owner.role != "admin":
            raise HTTPException(403, "Only an administrator can assign a department.")
        await tenant_record(db, Department, department, owner.organization_id)
    selected = set(body.ids)
    if not selected.issubset({item["id"] for item in account.workflows}):
        raise HTTPException(409, STALE)
    previous = set(account.managed)
    account.managed = {key: department or account.managed.get(key) for key in sorted(selected)}
    account.workflows = [
        row for row in account.workflows if not row.get("missing") or row["id"] in selected
    ]
    await record(
        db,
        owner,
        "selection_saved",
        {
            "added": sorted(selected - previous),
            "removed": sorted(previous - selected),
            "department_id": department,
        },
    )
    return public(account)


@router.post("/disconnect")
async def disconnect(
    body: Version, owner: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    account = await current(db, owner, body.revision)
    await db.delete(account)
    await record(db, owner, "disconnected", {"removed": len(account.managed)})
    return {"disconnected": True}
