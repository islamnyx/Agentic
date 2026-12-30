"""Check organization and owner boundaries on Control Center data."""

from httpx import ASGITransport, AsyncClient

from gateway.api.deps import get_db
from gateway.core.audit import AuditService
from gateway.core.security import hash_password
from gateway.main import app
from gateway.models import (
    Agent,
    DashboardMetric,
    Department,
    DepartmentAgent,
    KnowledgeItem,
    Organization,
    Tool,
    ToolCall,
    User,
)
from tests.helpers import agent_token


async def test_activity_and_metrics_visibility(test_db):
    db = test_db
    tool = Tool(name="lookup")
    org = Organization(name="Finance")
    other = Organization(name="Other")
    db.add_all([tool, org, other])
    await db.flush()
    password = hash_password("test-password")
    agents = []
    for i, tenant in enumerate([org, org, other]):
        user = User(
            role="admin",
            email=f"owner{i}@example.com",
            password_hash=password,
            organization_id=tenant.id,
        )
        db.add(user)
        await db.flush()
        agent = Agent(name=f"agent-{i}", owner_id=user.id, organization_id=tenant.id)
        db.add(agent)
        await db.flush()
        db.add(
            ToolCall(
                agent_id=agent.id,
                tool_id=tool.id,
                decision="allowed",
                parameters="private",
                result="private",
            )
        )
        await AuditService().append(db, "tool.decision", actor_id=agent.id, actor_type="agent")
        agents.append(agent)
    db.add(DashboardMetric(metric_name="work", metric_value=7, organization_id=other.id))
    sales = Department(name="Sales", organization_id=org.id)
    db.add(sales)
    await db.flush()
    db.add(DepartmentAgent(department_id=sales.id, agent_id=agents[0].id))
    payroll = KnowledgeItem(
        title="Payroll", category="hr", organization_id=org.id, is_confidential=True
    )
    budget = KnowledgeItem(
        title="Budget", category="finance", organization_id=org.id, is_confidential=True
    )
    db.add_all([payroll, budget])
    await db.commit()
    app.dependency_overrides[get_db] = lambda: db
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            owner = ("owner0@example.com", "test-password")
            bearer = {"Authorization": "Bearer " + await agent_token(db, agents[0])}
            for item in (payroll, budget):
                assert (
                    await client.get("/v1/knowledge/" + item.id, headers=bearer)
                ).status_code == 404
            for route in ("query", "organizations/" + org.id):
                assert (await client.get("/v1/knowledge/" + route, headers=bearer)).json() == []
            assignment = await client.post(
                "/v1/departments/assignments",
                auth=owner,
                json={"agent_id": agents[2].id, "department_id": sales.id},
            )
            assert assignment.status_code == 404
            assert (await client.get("/v1/activity", headers=bearer)).status_code == 401
            activity = await client.get("/v1/activity?decision=allowed", auth=owner)
            assert activity.status_code == 200 and len(activity.json()) == 1
            assert activity.json()[0]["agent_id"] == agents[0].id
            assert "private" not in activity.text
            assert (await client.get("/v1/activity?offset=1", auth=owner)).json() == []
            assert (
                await client.get("/v1/activity?agent_id=" + agents[1].id, auth=owner)
            ).json() == []
            assert len((await client.get("/v1/agents/", auth=owner)).json()) == 1
            assert (await client.get("/v1/metrics/dashboard", headers=bearer)).json() == []
            denied = await client.post(
                "/v1/metrics/dashboard",
                headers=bearer,
                json={"metric_name": "work", "metric_value": 3, "organization_id": other.id},
            )
            assert denied.status_code == 403
            audit = (await client.get("/v1/audit/export", headers=bearer)).json()
            assert audit["count"] == 1 and audit["entries"][0]["actor_id"] == agents[0].id
    finally:
        app.dependency_overrides.pop(get_db, None)
