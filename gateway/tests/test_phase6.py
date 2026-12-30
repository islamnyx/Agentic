"""Session policy acceptance tests. The invoice flow can run against real OPA/Postgres."""

import json
import os
from unittest.mock import patch

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from gateway.api.deps import get_db
from gateway.core.audit import AuditService
from gateway.core.opa import PolicyDecision
from gateway.main import app
from gateway.models import Agent, AuditEntry, Organization, SessionAwareRule, Tool, User
from tests.helpers import OWNER, agent_token, login, register


def allow():
    return PolicyDecision("allowed", ["permitted"], True, False, False)


async def invoice_flow(client, db):
    agent = await register(client)
    db.add_all([Tool(name="read_invoices"), Tool(name="email_customers")])
    await db.commit()
    headers = await login(client, agent)
    email = "/v1/tools/email_customers/invoke"
    body = {"parameters": {"to": "billing@example.com", "body": "Quarterly update"}}
    # Identical, neutral content before and after receipt of customer data.
    assert (await client.post(email, headers=headers, json=body)).status_code == 200
    read = await client.post("/v1/tools/read_invoices/invoke", headers=headers, json={})
    assert read.status_code == 200, read.text
    session = (await client.get("/v1/sessions/invoice-run", headers=headers)).json()
    assert session["current_label"] == "customer-supplied"
    blocked = await client.post(email, headers=headers, json=body)
    assert blocked.status_code == 409, blocked.text
    detail = blocked.json()["detail"]
    assert "Untrusted session" in detail["reasons"][0]
    review = "/v1/approvals/" + detail["approval_id"]
    assert (await client.post(review + "/approve", headers=headers)).status_code == 401
    request = (await client.get(review, auth=OWNER)).json()
    assert json.loads(request["parameters_json"]) == body["parameters"]
    assert json.loads(request["delegation_chain"])["session_id"] == "invoice-run"
    decision = await client.post(review + "/approve", auth=OWNER)
    assert decision.json()["approver_id"] == agent["owner_id"]
    assert (await client.post(email, headers=headers, json=body)).status_code == 200
    assert (await client.post(email, headers=headers, json=body)).status_code == 409
    assert await AuditService().verify(db) == (True, None)
    records = await db.scalars(select(AuditEntry).where(AuditEntry.action == "tool.decision"))
    assert any(json.loads(row.details)["decision"] == "require_approval" for row in records)


async def test_invoice_to_email(client, test_db):
    with patch("gateway.api.v1.tools.evaluate_policy", side_effect=lambda doc: allow()):
        await invoice_flow(client, test_db)


@pytest.mark.skipif(
    not os.getenv("GATEWAY_TEST_POSTGRES_URL"), reason="requires fresh migrated DB and OPA"
)
async def test_invoice_live_stack(client):
    """Opt in only with a dedicated empty migrated PostgreSQL test database."""
    engine = create_async_engine(os.environ["GATEWAY_TEST_POSTGRES_URL"])
    try:
        async with AsyncSession(engine, expire_on_commit=False) as db:
            app.dependency_overrides[get_db] = lambda: db
            await invoice_flow(client, db)
    finally:
        await engine.dispose()


async def test_session_ownership_rotation_and_revocation(client, test_db):
    agent = await register(client)
    old = await login(client, agent)
    headers = await login(client, agent)
    assert (await client.get("/v1/labels", headers=old)).status_code == 401
    response = await client.post(
        "/v1/sessions",
        headers=headers,
        json={
            "session_id": "invoice-run",
            "labels": ["customer-supplied", "web"],
            "metadata": {"n": 1},
        },
    )
    assert response.status_code == 201 and response.json()["metadata"] == {"n": 1}
    path = "/v1/sessions/invoice-run"
    update = await client.patch(
        path, headers=headers, json={"labels": ["internal"], "current_label": "internal"}
    )
    assert update.json()["current_label"] == "web"
    test_db.add(Tool(name="lookup"))
    await test_db.commit()
    for params, status in [({"session_id": "unbound"}, 403), ({"data_labels": ["bad"]}, 422)]:
        result = await client.post(
            "/v1/tools/lookup/invoke", headers=headers, json={"parameters": params}
        )
        assert result.status_code == status
    other = Organization(name="Other")
    test_db.add(other)
    await test_db.flush()
    owner = User(email="other@example.com", password_hash="unused", organization_id=other.id)
    test_db.add(owner)
    await test_db.flush()
    foreign = Agent(name="other", organization_id=other.id, owner_id=owner.id)
    test_db.add(foreign)
    await test_db.flush()
    foreign_headers = {"Authorization": "Bearer " + await agent_token(test_db, foreign)}
    assert (await client.get(path, headers=foreign_headers)).status_code == 404
    assert (
        await client.patch(path, headers=foreign_headers, json={"labels": []})
    ).status_code == 404
    revoke = await client.post("/v1/auth/revoke/" + agent["id"], auth=OWNER)
    assert revoke.status_code == 200
    assert (await client.get(path, headers=headers)).status_code == 401


async def test_persistent_labels_mcp_and_deny_priority(client, test_db):
    agent = await register(client)
    headers = await login(client, agent)
    test_db.add_all(
        [
            Tool(name="lookup"),
            Tool(
                name="mail",
                connector_type="mcp",
                config=json.dumps({"url": "https://example.invalid"}),
            ),
            Tool(name="outbox", connector_type="smtp"),
        ]
    )
    await test_db.commit()
    resource = {"resource_type": "document", "resource_id": "doc-1"}
    label = await client.post(
        "/v1/labels",
        headers=headers,
        json={
            **resource,
            "label": "web",
            "metadata": {"source": "import"},
        },
    )
    assert label.status_code == 201 and label.json()["metadata"] == {"source": "import"}
    with patch("gateway.api.v1.tools.evaluate_policy", return_value=allow()) as opa:
        response = await client.post(
            "/v1/tools/lookup/invoke", headers=headers, json={"parameters": resource}
        )
        assert response.status_code == 200
        assert "web" in opa.call_args.args[0]["context"]["data_labels"]
        gated = await client.post("/v1/tools/outbox/invoke", headers=headers, json={})
        assert gated.status_code == 409
    with (
        patch("gateway.mcp.proxy.evaluate_policy", return_value=allow()),
        patch("gateway.mcp.proxy.httpx.AsyncClient") as outbound,
    ):
        result = await client.post(
            "/v1/mcp/mail",
            headers=headers,
            json={"method": "tools/call", "params": {"name": "send"}},
        )
        assert result.status_code == 409 and result.json()["detail"]["approval_id"]
        outbound.assert_not_called()
    test_db.add(
        SessionAwareRule(
            name="no email",
            condition=json.dumps({"tool_category": "email", "session_label": "web"}),
            action="deny",
        )
    )
    await test_db.commit()
    with patch("gateway.api.v1.tools.evaluate_policy", return_value=allow()):
        denied = await client.post("/v1/tools/outbox/invoke", headers=headers, json={})
        assert denied.status_code == 403 and "no email" in denied.text


async def test_playwright_uses_bound_session_before_forwarding(client, test_db):
    from gateway.connectors.playwright import PlaywrightConnector
    from gateway.mcp.proxy import McpApprovalRequired

    agent_data = await register(client)
    agent = await test_db.get(Agent, agent_data["id"])
    test_db.add(
        Tool(
            name="browser",
            connector_type="mcp",
            config=json.dumps({"url": "https://example.invalid"}),
        )
    )
    await test_db.commit()
    headers = await login(client, agent_data)
    await client.post(
        "/v1/sessions", headers=headers, json={"session_id": "invoice-run", "labels": ["web"]}
    )
    connector = PlaywrightConnector(
        {"mcp_server": "browser"}, db=test_db, agent=agent, session_id="invoice-run"
    )
    with (
        patch("gateway.mcp.proxy.evaluate_policy", return_value=allow()) as opa,
        patch("gateway.mcp.proxy.httpx.AsyncClient") as outbound,
    ):
        with pytest.raises(McpApprovalRequired):
            await connector.execute({"mcp_tool": "navigate"})
        outbound.assert_not_called()
        assert opa.call_args.args[0]["context"]["session_id"] == "invoice-run"


async def test_knowledge_provenance_follows_visible_items_only(client, test_db):
    from gateway.models import KnowledgeItem

    agent = await register(client)
    headers = await login(client, agent)
    org = agent["organization_id"]
    visible = KnowledgeItem(title="Invoice", organization_id=org)
    hidden = KnowledgeItem(title="Payroll", organization_id=org, is_confidential=True)
    test_db.add_all([visible, hidden, Tool(name="email_customers")])
    await test_db.commit()
    for item, label in [(visible, "customer-supplied"), (hidden, "web")]:
        response = await client.post(
            "/v1/labels",
            headers=headers,
            json={
                "resource_type": "knowledge_item",
                "resource_id": item.id,
                "label": label,
            },
        )
        assert response.status_code == 201
    items = await client.get("/v1/knowledge/query", headers=headers)
    assert [item["id"] for item in items.json()] == [visible.id]
    session = (await client.get("/v1/sessions/invoice-run", headers=headers)).json()
    assert session["labels"] == ["internal", "customer-supplied"]
    with patch("gateway.api.v1.tools.evaluate_policy", return_value=allow()):
        result = await client.post("/v1/tools/email_customers/invoke", headers=headers, json={})
        assert result.status_code == 409


async def test_registry_and_deployment_rules_require_operator(client, test_db, monkeypatch):
    from pydantic import SecretStr

    from gateway.core.config import settings

    agent = await register(client)
    headers = await login(client, agent)
    operator = {"X-Operator-Key": "test-operator"}
    monkeypatch.setattr(settings, "OPERATOR_KEY", SecretStr(operator["X-Operator-Key"]))
    tool = {"name": "mail", "connector_type": "smtp", "config": "{}"}
    rule = {
        "name": "limit mail",
        "condition": {"session_label": "internal", "tool_category": "email"},
        "action": "deny",
    }
    for route, body in [("/v1/tools/", tool), ("/v1/session-rules", rule)]:
        assert (await client.post(route, headers=headers, json=body)).status_code == 403
        result = await client.post(route, headers=operator, json=body)
        assert result.status_code == 201, result.text
    listing = (await client.get("/v1/tools/", headers=headers)).json()
    assert len(listing) == 1 and "config" not in listing[0]
    with patch("gateway.api.v1.tools.evaluate_policy", return_value=allow()):
        result = await client.post("/v1/tools/mail/invoke", headers=headers, json={})
        assert result.status_code == 403 and "limit mail" in result.text
    assert await AuditService().verify(test_db) == (True, None)
