# Integration Hub

[[phase-7|Control Center]] · [[../todo#Integration Hub · Option C|Roadmap]]

## Try it without an account

With the console running, open [the guided demo](http://localhost:3000/#demo-integrations). Choose **Connect n8n → Connect sample account**. Filter by **Active**, check a few workflows and choose **Save selection**. Visit **Agents** to see the workflows you picked. Exiting the demo clears your changes.

![Integration catalog showing guided and developer setup](integration-hub.png)

## Connect your n8n account

1. Sign in to Agentic as an owner. Open **Integrations → Connect n8n**.
2. In n8n, open **Settings → n8n API → Create API key**. Name the key *Agentic*. If your plan supports custom permissions, select only `workflow:list`. Copy the key. [n8n's API key guide](https://docs.n8n.io/api/authentication/) explains plan availability and permissions. Keys without custom permissions can have broader access.
3. In Agentic, enter the workspace address you use to sign in, such as `https://your-team.app.n8n.cloud`. Paste the key into **n8n API key** and choose **Find my workflows**. Keep your password private.
4. Search by name or ID, filter by status or choose **Select all shown**. The selected count includes choices hidden by a filter. Choose **Selected** to review them. Administrators can assign one department to the entire selection or keep existing departments.
5. Choose **Save selection**. Your choices appear in **Agents** and **Integrations → My connections**. Your workflows continue to run in n8n. This connection lets you organize workflows and see their active status. It does not start, edit or pause workflows, monitor individual runs or enforce approvals.

![Selecting three sample workflows for Finance](n8n-workflows.png)

### Keep the list up to date

Open **Manage workflows** to fetch the latest list, or choose **Refresh** before making changes. New workflows start unchecked. Agentic keeps track of renamed workflows by ID, even if two workflows have the same name. If a selected workflow disappears from the API, it stays marked **Unavailable** until you uncheck it and save. A failed refresh leaves the last saved list intact.

- **Wrong key or expired key** — Choose **Update API key** to reconnect without losing your choices. Check that the key belongs to this workspace and can list workflows.
- **A workflow is missing** — Check the projects accessible to the key in n8n and clear any search or filter. Agentic reads every [page of results](https://docs.n8n.io/api/pagination/) the API returns.
- **Remove a workflow** — Uncheck it and save. The workflow stays in n8n.
- **Switch workspaces** — Each owner can connect one workspace per organization. **Disconnect n8n** deletes the saved key, workflow list and selection from Agentic. Revoke unneeded keys in n8n.

## Register a client for gateway actions

Use this separate flow to test access to the gateway. Sign in as an owner and open **Integrations**. Pick **Python**, **REST API** or **Connect n8n → Use manual setup instead**.

1. Give the connection a name. Administrators can select an existing department and a role. The role describes the assignment. Tool permissions are selected separately.
2. Leave all tools unchecked to try the connection first. Select only the tools you want this agent to request. Each request still goes through gateway policy.
3. Review the owner and access. **Register connection** creates an agent. It does not authenticate with the provider, download a workflow or change an existing agent.
4. Confirm the gateway address on the test screen. The address must be reachable by the client. Use a local loopback address only for a client running on the same machine outside Docker. For a hosted service, use an administrator-provided HTTPS endpoint.
5. Choose **Create token**. Copy the token into the client's credential store. Treat it like a password. Leaving the screen clears the copy from the page. **Replace token** invalidates the previous one immediately. The default lifetime is 30 minutes.
6. Follow the instructions below. The status refreshes every 15 seconds while the page is visible. **Check status** refreshes it immediately.

### n8n

You can type the workflow name or select an [n8n JSON export](https://docs.n8n.io/workflows/export-import/) up to 2 MB. Only the selected name and reviewed registration details go to Agentic. The browser reads the file locally. Keep the original export private.

Download the test workflow from the test screen. Import the JSON into a new n8n workflow. Open **Check in with Agentic**, add a [Bearer Auth credential](https://docs.n8n.io/integrations/builtin/credentials/httprequest/) and paste the temporary token into that credential. Save and run the workflow manually. The download contains no token.

We verified the download with the n8n 3.7.6 CLI in an isolated environment. We set the test gateway address, supplied workflow identifiers and attached a temporary Bearer Auth credential. The gateway recorded the check-in. No customer workflow or business system was involved.

This test sends one request. Connecting the actual workflow's business actions requires routing those actions through the gateway. Ongoing monitoring and an n8n node for approvals are still on the roadmap.

### Python

From the project root, install the [Python client](../../sdk/python/README.md) with `python -m pip install ./sdk/python`. Set `AGENTIC_TOKEN` in the client environment. The setup screen generates the example for your gateway.

### REST API

Supply the agent token in the client environment. For a local installation, run the following command.

```bash
curl --fail-with-body -X POST http://127.0.0.1:8000/v1/integrations/check-in \
  -H "Authorization: Bearer $AGENTIC_TOKEN"
```

The response contains the agent ID and check-in time. A token can also request its registered tools through `POST /v1/tools/{tool}/invoke`. Only calls routed through Agentic receive gateway enforcement.

## Understand the status

| Status | Meaning and next step |
| --- | --- |
| Setup needed | Registration is saved. Create a temporary token. |
| Waiting for check-in | The current token has no receipt. Check the gateway address, confirm the token is in the client and run the test. |
| Check-in received | A client presented this token. The timestamp shows when. Provider ownership, ongoing connectivity and business outcomes require separate evidence. |
| Token expired | Create a new token, replace the credential in the client and test again. |
| Revoked | Access is disabled for the entire agent. Outstanding approvals expire. Register a new connection if needed. |

## Developer notes

Apply Alembic migration `0012` before updating the console. Set a stable, private gateway `SECRET_KEY` or configure Vault before saving a live n8n key. The default development key is rejected. Use HTTPS for hosted deployments. Public workspaces use HTTPS on port 443. For a private instance, an administrator must set `N8N_TRUSTED_BASE_URL` to the exact workspace base URL reachable from the gateway. In Docker, localhost points to the gateway container. Prefer HTTPS for private networks too.

The server uses the signed-in owner for `GET /v1/integrations`, `POST /v1/integrations`, `POST /v1/integrations/n8n/{connect,refresh,selection,disconnect}` and `POST /v1/integrations/{agent_id}/token`. The client check-in uses a short-lived agent token. Each replacement needs a fresh check-in. The audit log records account changes, registration, token issuance, check-ins and revocation.
