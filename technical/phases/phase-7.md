# Phase 7 - Control Center

[[phase-6|Previous phase]] · [[../todo|MVP checklist]] · [[phase-8|Next phase]]

## Try the console

Run `docker compose up --build` from the repository root, then open [the Control Center](http://localhost:3000). Choose **Explore demo workspace** to use the sample agents. Changes in the demo disappear when you reload or leave. The demo makes no approval, registration or revocation requests to the gateway.

![Control Center showing the demo workspace](control-center.png)

See the [[integration-hub|Integration Hub guide]] for n8n, Python and REST setup.

## Use a live account

Create an organization and its first owner using the [local setup instructions](../../README.md#local-setup-and-authentication). Sign in with that email and password. An owner sees their own agents within the organization.

1. Choose **Add agent**, enter a name and list its tool scopes separated by commas. Copy the agent ID from its details for the gateway token request.
2. Check **Activity** for gateway decisions. Search the loaded calls, filter by decision or load older calls. The overview counts the current UTC hour and 23 preceding hours. Labels use your browser's time zone. Live data refreshes every 15 seconds while the tab is visible, with updates paused during reviews and while browsing older calls.
3. In **Approvals**, inspect the exact parameters, delegation and expiration. **Approve once** lets the agent retry the matching request. The operator must still arrange the retry. **History** shows the latest 100 decisions and the reviewer.
4. Inspect the built-in session policy and configured session rules under **Policies**. Deployment changes use the operator API.
5. Open **Audit log** to see up to 100 events for your account and agents. **Verify chain** checks the entire installation and reports the result without returning anyone else's events.
6. In **Agents**, select an agent and confirm **Revoke access** to disable it, revoke its tokens and expire outstanding approvals. There is no reactivation button.

The browser uses a 30-minute HttpOnly, SameSite Strict cookie. The Next.js server forwards only supported operations to the gateway. Sign out to invalidate the session. Keep the local stack on loopback. Use TLS and set `CONSOLE_SECURE_COOKIE=true` behind a TLS proxy.

## Reproduce the browser checks

Use Node.js 24 and a Python 3.12 virtual environment. From the repository root, run the commands below. The test starts a production console and a temporary SQLite gateway on loopback, uses mock tools in dry-run mode and shuts both down.

```bash
python -m pip install -r gateway/requirements.txt ./sdk/python playwright==1.66.1
python -m playwright install chromium
cd console
npm ci
npm run format:check
npm run typecheck
npm run build
python tests/smoke.py
```

Set `CHROMIUM_PATH` to use an installed Chromium executable. Set `CONSOLE_SCREENSHOTS` to a directory to save desktop and phone screenshots.

## Remaining work

The Python SDK, guided n8n check-in and read-only n8n workflow discovery are available. Owners can pick existing workflows without exporting files and review their selections in Agents. Discovery for other providers, run monitoring, additional adapters, Company Brain access management and business outcomes such as completed tasks and costs remain open.
