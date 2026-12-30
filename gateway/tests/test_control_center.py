"""Control Center contracts for operators, owners and agents."""

from tests.helpers import OWNER, login, register


async def test_metrics_and_incident_lifecycle(client):
    agent = await register(client)
    client.headers.update(await login(client, agent))
    dashboard = "/v1/metrics/dashboard"
    cost = "/v1/metrics/agent-costs"
    incidents = "/v1/metrics/security-incidents"
    sample = await client.post(dashboard, json={"metric_name": "completed", "metric_value": 3})
    assert sample.status_code == 201
    metrics = await client.get(dashboard, params={"metric_name": "completed"})
    assert metrics.json() == [sample.json()]
    record = {"agent_id": agent["id"], "cost_type": "tool_call", "amount": 2.5}
    charge = await client.post(cost, json=record)
    assert charge.status_code == 201 and charge.json()["currency"] == "USD"
    costs = await client.get(cost, params={"agent_id": agent["id"], "cost_type": "tool_call"})
    assert costs.json() == [charge.json()]
    assert (await client.post(cost, json={**record, "agent_id": "other"})).status_code == 403
    event = {"incident_type": "policy_denied", "severity": "high"}
    incident = await client.post(incidents, json=event)
    assert incident.status_code == 201 and incident.json()["actor_id"] == agent["id"]
    query = {**event, "resolved": False}
    assert (await client.get(incidents, params=query)).json() == [incident.json()]
    resolved = await client.post(incidents + "/" + incident.json()["id"] + "/resolve")
    assert resolved.json()["resolved"]
    assert (await client.get(incidents, params=query)).json() == []
    assert (await client.post(incidents + "/missing/resolve")).status_code == 404


async def test_admin_enrollment_and_team_access(client):
    agent = await register(client)
    org = agent["organization_id"]
    member = {"organization_id": org, "email": "member@example.com", "password": "test-password"}
    assert (await client.post("/v1/agents/users", json=member)).status_code == 401
    client.auth = OWNER
    assert (await client.post("/v1/agents/users", json=member)).status_code == 201
    assert (await client.get("/v1/agents/organizations/" + org)).json()["id"] == org
    assert (await client.get("/v1/agents/users/" + agent["owner_id"])).json()["email"] == OWNER[0]
    assert (await client.get("/v1/agents/" + agent["id"])).json() == agent
    path = "/v1/departments"
    dept = await client.post(
        path + "/",
        json={"organization_id": org, "name": "Finance", "manager_agent_id": agent["id"]},
    )
    dept_id = dept.json()["id"]
    assert (await client.get(path + "/" + dept_id)).json() == dept.json()
    team = await client.post(
        path + "/teams", json={"organization_id": org, "name": "Invoices", "department_id": dept_id}
    )
    team_id = team.json()["id"]
    assert (await client.get(path + "/teams/" + team_id)).json() == team.json()
    assignment = await client.post(
        path + "/assignments",
        json={"agent_id": agent["id"], "team_id": team_id, "department_id": dept_id},
    )
    assert assignment.status_code == 201, assignment.text
    memberships = await client.get(path + "/agents/" + agent["id"] + "/assignments")
    assert memberships.json() == [assignment.json()]
    item = await client.post(
        "/v1/knowledge/",
        json={
            "title": "Team notes",
            "department_id": dept_id,
            "organization_id": org,
            "is_confidential": True,
        },
    )
    item_path = "/v1/knowledge/" + item.json()["id"]
    assert (await client.patch(item_path, json={"title": "Revised"})).status_code == 200
    assert (
        await client.post(
            "/v1/knowledge/access",
            json={"knowledge_item_id": item.json()["id"], "team_id": team_id},
        )
    ).status_code == 201
    headers = await login(client, agent)
    assert (await client.get(item_path, auth=None, headers=headers)).json()["title"] == "Revised"
