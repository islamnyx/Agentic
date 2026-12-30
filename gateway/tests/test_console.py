"""Owner console sessions, summaries and revocation."""

from datetime import UTC, datetime, timedelta
from unittest.mock import patch

from sqlalchemy import select

from gateway.core.opa import PolicyDecision
from gateway.models import Agent, ConsoleSession, Tool, ToolCall, User
from tests.helpers import OWNER, login, register


async def test_console_access_and_logout(client, test_db):
    agent = await register(client)
    agent_headers = await login(client, agent)
    path = "/v1/console/"
    assert (await client.get(path + "overview", headers=agent_headers)).status_code == 401
    result = await client.post(path + "session", auth=OWNER)
    assert result.status_code == 200
    token = result.json()["token"]
    headers = {"X-Console-Session": token}
    stored = await test_db.scalar(select(ConsoleSession))
    assert stored.digest != token
    assert (await client.get(path + "overview", headers=headers)).json()["email"] == OWNER[0]
    assert (await client.get(path + "rules", headers=headers)).json() == []
    assert (await client.post(path + "session", headers=headers)).status_code == 401
    assert (await client.delete(path + "session", headers=headers)).status_code == 204
    assert (await client.get(path + "overview", headers=headers)).status_code == 401
    new = (await client.post(path + "session", auth=OWNER)).json()
    stored = await test_db.scalar(select(ConsoleSession))
    stored.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    await test_db.commit()
    assert (
        await client.get(path + "overview", headers={"X-Console-Session": new["token"]})
    ).status_code == 401


async def test_overview_approval_and_emergency_stop(client, test_db):
    agent = await register(client)
    bearer = await login(client, agent)
    tool = Tool(name="mail")
    user = User(
        email="another@example.com",
        password_hash="unused",
        organization_id=agent["organization_id"],
    )
    test_db.add_all([tool, user])
    await test_db.flush()
    other = Agent(name="private", owner_id=user.id, organization_id=user.organization_id)
    test_db.add(other)
    await test_db.flush()
    test_db.add(ToolCall(tool_id=tool.id, agent_id=other.id, decision="denied"))
    await test_db.commit()
    session = (await client.post("/v1/console/session", auth=OWNER)).json()
    headers = {"X-Console-Session": session["token"]}
    with patch(
        "gateway.api.v1.tools.evaluate_policy",
        return_value=PolicyDecision("require_approval", ["review"], False, False, True),
    ):
        for i in range(2):
            result = await client.post(
                "/v1/tools/mail/invoke", headers=bearer, json={"parameters": {"index": i}}
            )
            assert result.status_code == 409
    overview = (await client.get("/v1/console/overview", headers=headers)).json()
    assert len(overview["agents"]) == 1
    assert len(overview["pending"]) == 2
    assert len(overview["buckets"]) == 1 and overview["buckets"][0]["count"] == 2
    request = overview["pending"][0]
    assert (
        await client.post("/v1/approvals/" + request["id"] + "/approve", headers=headers)
    ).status_code == 200
    assert (await client.post("/v1/auth/revoke/" + other.id, headers=headers)).status_code == 404
    assert (await client.post("/v1/auth/revoke/" + agent["id"], headers=headers)).status_code == 200
    after = (await client.get("/v1/console/overview", headers=headers)).json()
    assert after["pending"] == [] and after["history"][0]["status"] == "expired"
    assert after["agents"][0]["revoked_at"]
    assert (await client.get("/v1/tools/", headers=bearer)).status_code == 401
    entries = (await client.get("/v1/console/audit", headers=headers)).json()
    assert entries[0]["action"] == "agent.revoked" and "details" not in entries[0]
    assert (await client.post("/v1/console/verify", headers=headers)).json()["ok"]
