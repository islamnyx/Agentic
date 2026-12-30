"""Integration setup is owner-scoped. Only an active client can prove contact."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import select

from gateway.models import AgentToken, Department, Organization, Tool
from tests.helpers import OWNER, register

PATH = "/v1/integrations"


async def test_connection_lifecycle(client, test_db):
    original = await register(client)
    dept = Department(name="Finance", organization_id=original["organization_id"])
    test_db.add_all(
        [
            dept,
            Tool(name="invoices", config='{"internal":"hidden"}'),
            Tool(name="disabled", is_active=False),
        ]
    )
    await test_db.commit()
    options = await client.get(PATH, auth=OWNER)
    assert options.json()["tools"] == ["invoices"] and "hidden" not in options.text
    assert options.json()["departments"] == [{"id": dept.id, "name": "Finance"}]
    assert (await client.get(PATH)).status_code == 401
    setup = {
        "source": "n8n",
        "name": "Follow-up",
        "tools": ["invoices"],
        "department_id": dept.id,
        "role": "Reader",
    }
    created = await client.post(PATH, auth=OWNER, json=setup)
    assert created.status_code == 201, created.text
    aid = created.json()["id"]

    async def current():
        return (await client.get(PATH, auth=OWNER)).json()["connections"][0]

    assert (await current())["assignments"] == [{"name": "Finance", "role": "Reader"}]
    assert (await current())["expires_at"] is None
    issue = f"{PATH}/{aid}/token"
    assert (await client.post(PATH + "/check-in", auth=OWNER)).status_code == 401
    token = await client.post(issue, auth=OWNER)
    assert token.headers["cache-control"] == "no-store"
    bearer = {"Authorization": "Bearer " + token.json()["access_token"]}
    assert (await client.get(PATH, headers=bearer)).status_code == 401
    assert (await client.post(PATH + "/check-in", headers=bearer)).json()["agent_id"] == aid
    assert (await current())["checked_at"]
    assert "access_token" not in (await client.get(PATH, auth=OWNER)).text
    fresh = await client.post(issue, auth=OWNER)
    assert (await current())["checked_at"] is None
    assert (await client.post(PATH + "/check-in", headers=bearer)).status_code == 401
    fresh_headers = {"Authorization": "Bearer " + fresh.json()["access_token"]}
    assert (await client.post(PATH + "/check-in", headers=fresh_headers)).status_code == 200
    live = await test_db.scalar(
        select(AgentToken).where(AgentToken.agent_id == aid, AgentToken.revoked_at.is_(None))
    )
    live.expires_at = datetime.now(UTC) - timedelta(seconds=10)
    await test_db.commit()
    assert (await client.post(PATH + "/check-in", headers=fresh_headers)).status_code == 401
    last = await client.post(issue, auth=OWNER)
    await client.post("/v1/auth/revoke/" + aid, auth=OWNER)
    assert (await current())["revoked"]
    assert (await client.post(issue, auth=OWNER)).status_code == 403
    assert (
        await client.post(
            PATH + "/check-in", headers={"Authorization": "Bearer " + last.json()["access_token"]}
        )
    ).status_code == 401
    audit = await client.get("/v1/console/audit", auth=OWNER)
    assert "integration.checked_in" in audit.text and "integration.registered" in audit.text
    assert (await client.post("/v1/console/verify", auth=OWNER)).json()["ok"]


async def test_owner_and_organization_boundaries(client, test_db):
    original = await register(client)
    org = Organization(name="Other")
    test_db.add(org)
    await test_db.flush()
    dept = Department(name="Other", organization_id=org.id)
    test_db.add(dept)
    await test_db.commit()
    body = {"source": "python", "name": "Invoices"}
    for invalid in [
        {"name": " "},
        {"source": "unknown"},
        {"tools": ["a,b"]},
        {"owner_id": str(uuid4())},
        {"tools": ["missing"]},
    ]:
        assert (await client.post(PATH, json={**body, **invalid}, auth=OWNER)).status_code == 422
    assert (
        await client.post(PATH, json={**body, "department_id": dept.id}, auth=OWNER)
    ).status_code == 404
    owner2 = ("second@example.com", "example-password")
    org_id = original["organization_id"]
    await client.post(
        "/v1/agents/users",
        auth=OWNER,
        json={"organization_id": org_id, "email": owner2[0], "password": owner2[1], "role": "user"},
    )
    assert (
        await client.post(PATH, json={**body, "department_id": dept.id}, auth=owner2)
    ).status_code == 403
    aid = (await client.post(PATH, json=body, auth=OWNER)).json()["id"]
    assert (await client.get(PATH, auth=owner2)).json()["connections"] == []
    assert (await client.post(f"{PATH}/{aid}/token", auth=owner2)).status_code == 404
    assert (await client.post(f"{PATH}/{original['id']}/token", auth=OWNER)).status_code == 404
