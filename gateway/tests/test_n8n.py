"""Check account privacy, pagination, explicit selection and refresh semantics."""

import asyncio
import json
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest
from fastapi import HTTPException
from sqlalchemy import select

from gateway.api.v1 import n8n
from gateway.connectors import n8n as connector
from gateway.core.config import settings
from gateway.models import AuditEntry, Department, N8nAccount
from tests.helpers import OWNER, login, register

BASE = "https://workflow.example.com"
PATH = "/v1/integrations/n8n/"
AUTH = {"url": BASE, "api_key": "sample-secret-value"}


def row(key="A", name="Invoices"):
    return {"id": key, "name": name, "active": True, "archived": False}


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setattr(settings, "SECRET_KEY", "test-configuration")
    monkeypatch.setattr(settings, "N8N_TRUSTED_BASE_URL", BASE)


async def test_pagination_and_minimization(monkeypatch, key):
    real = httpx.AsyncClient
    calls = []
    monkeypatch.setattr(settings, "N8N_TRUSTED_BASE_URL", "")
    resolver = AsyncMock(return_value=[(None, None, None, None, ("1.1.1.1", 443))])
    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", resolver)

    def listing(request):
        calls.append(request)
        assert request.url.host == "1.1.1.1"
        assert request.headers["Host"] == "workflow.example.com"
        assert request.extensions["sni_hostname"] == "workflow.example.com"
        assert request.headers["X-N8N-API-KEY"] == AUTH["api_key"]
        assert request.url.path == "/api/v1/workflows"
        if "cursor" not in request.url.params:
            return httpx.Response(
                200,
                json={
                    "data": [{**row(), "nodes": [{"config": "private"}]}],
                    "nextCursor": "abc+123=",
                },
            )
        assert request.url.params["cursor"] == "abc+123="
        return httpx.Response(200, json={"data": [row(), row("B")]})

    monkeypatch.setattr(
        httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(listing), **kw)
    )
    assert await connector.discover(BASE, AUTH["api_key"]) == [row(), row("B")]
    resolver.assert_awaited_once()
    assert len(calls) == 2


@pytest.mark.parametrize("reply", [401, 403, 302, 429, 500, "repeat", "empty"])
async def test_bad_pages_are_not_partial_success(monkeypatch, key, reply):
    real = httpx.AsyncClient

    def listing(request):
        if isinstance(reply, int):
            return httpx.Response(reply, text="private", headers={"location": BASE + "/other"})
        return httpx.Response(
            200, json={} if reply == "empty" else {"data": [row()], "nextCursor": "same"}
        )

    monkeypatch.setattr(
        httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(listing), **kw)
    )
    with pytest.raises(HTTPException) as error:
        await connector.discover(BASE, AUTH["api_key"])
    assert error.value.status_code == 502 and "private" not in error.value.detail


async def test_urls(key):
    assert connector.normalize("team.app.n8n.cloud/") == "https://team.app.n8n.cloud"
    for suffix in ("/home/workflows", "/settings/api", "/workflow/123"):
        assert connector.normalize("team.app.n8n.cloud" + suffix) == "https://team.app.n8n.cloud"
    assert connector.normalize(BASE + "/custom/api/v1/") == BASE + "/custom"
    for value in (
        "http://test.example",
        "https://test.example?value=1",
        "https://a@b",
        "ftp://test.example",
    ):
        with pytest.raises(HTTPException):
            connector.normalize(value)
    with pytest.raises(HTTPException):
        await connector.destination("https://127.0.0.1")


async def test_sync_selection_and_disconnect(client, test_db, monkeypatch, key):
    seed = await register(client)
    dep = Department(name="Sales", organization_id=seed["organization_id"])
    test_db.add(dep)
    await test_db.commit()
    discover = AsyncMock(return_value=[row(), row("B")])
    monkeypatch.setattr(n8n, "discover", discover)

    async def post(path, body, owner=OWNER):
        return await client.post(PATH + path, json=body, auth=owner)

    assert (
        await client.post(PATH + "connect", headers=await login(client, seed), json=AUTH)
    ).status_code == 401
    malformed = await post("connect", {**AUTH, "url": ""})
    assert malformed.status_code == 422 and AUTH["api_key"] not in malformed.text
    result = await post("connect", AUTH)
    assert result.status_code == 200, result.text
    rev = result.json()["revision"]
    assert AUTH["api_key"] not in result.text
    saved = await test_db.scalar(select(N8nAccount))
    assert AUTH["api_key"] not in json.dumps(saved.encrypted_key)
    assert (await post("selection", {"revision": rev, "ids": ["missing"]})).status_code == 409
    assert (
        await post("selection", {"revision": rev, "ids": ["A"], "department_id": str(uuid4())})
    ).status_code == 404
    selected = (
        await post("selection", {"revision": rev, "ids": ["A", "B", "A"], "department_id": dep.id})
    ).json()
    assert selected["managed"] == {"A": dep.id, "B": dep.id}
    assert (await post("disconnect", {"revision": rev})).status_code == 409
    other = ("another@example.com", "example-password")
    await client.post(
        "/v1/agents/users",
        auth=OWNER,
        json={
            "organization_id": seed["organization_id"],
            "email": other[0],
            "password": other[1],
            "role": "user",
        },
    )
    assert (await client.get("/v1/integrations", auth=other)).json()["n8n"] is None
    assert (
        await post("selection", {"revision": selected["revision"], "ids": []}, other)
    ).status_code == 409
    discover.return_value = [row("B", "Renamed"), row("C")]
    updated = (await post("refresh", {"revision": selected["revision"]})).json()
    discover.assert_awaited_with(BASE, AUTH["api_key"])
    assert updated["workflows"] == [row("B", "Renamed"), row("C"), {**row(), "missing": True}]
    assert updated["managed"] == selected["managed"]
    discover.side_effect = HTTPException(502, "Try again")
    assert (await post("refresh", {"revision": updated["revision"]})).status_code == 502
    assert (await client.get("/v1/integrations", auth=OWNER)).json()["n8n"] == updated
    discover.side_effect = None
    replacement = (
        await post(
            "connect", {**AUTH, "api_key": "replacement-key", "revision": updated["revision"]}
        )
    ).json()
    assert replacement["managed"] == updated["managed"]
    removed = (await post("selection", {"ids": ["C"], "revision": replacement["revision"]})).json()
    assert removed["managed"] == {"C": None} and len(removed["workflows"]) == 2
    assert (await post("disconnect", {"revision": removed["revision"]})).status_code == 200
    assert await test_db.scalar(select(N8nAccount)) is None
    entries = (await test_db.scalars(select(AuditEntry))).all()
    assert entries and all(AUTH["api_key"] not in (event.details or "") for event in entries)
