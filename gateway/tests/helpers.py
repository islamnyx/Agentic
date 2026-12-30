"""Issue tokens through the same rotation and storage code used by login."""

from sqlalchemy.ext.asyncio import AsyncSession

from gateway.api.v1.auth import issue_agent_token
from gateway.models import Agent


async def agent_token(db: AsyncSession, agent: Agent) -> str:
    return (await issue_agent_token(db, agent, agent.id)).access_token


OWNER = ("finance@example.com", "review-password")


async def register(client):
    org = (await client.post("/v1/agents/organizations", json={"name": "Demo"})).json()
    user = await client.post(
        "/v1/agents/users",
        json={
            "email": OWNER[0],
            "role": "admin",
            "password": OWNER[1],
            "organization_id": org["id"],
        },
    )
    assert user.status_code == 201, user.text
    agent = await client.post(
        "/v1/agents/",
        auth=OWNER,
        json={
            "name": "Finance",
            "scopes": "email_customers,read_invoices,lookup,mail",
            "organization_id": org["id"],
            "owner_id": user.json()["id"],
        },
    )
    assert agent.status_code == 201, agent.text
    return agent.json()


async def login(client, agent, session="invoice-run"):
    response = await client.post(
        "/v1/auth/login",
        auth=OWNER,
        json={
            "agent_id": agent["id"],
            "session_id": session,
        },
    )
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}
