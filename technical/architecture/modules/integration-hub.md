# Architecture — Integration Hub & Secure Execution Gateway

The Hub connects clients to Agentic. The gateway controls the actions those clients route through it. Direct connections from an existing workflow to a business system remain outside this boundary. See [[../../phases/integration-hub|Setup and troubleshooting]] and [[../../todo#Integration Hub · Option C|the roadmap]].

## What the Hub verifies

1. **Registration** records the owner's chosen source, agent identity, selected tool names and optional department assignment. The browser reads n8n export names locally. The provider label is supplied by the owner.
2. **Check-in** authenticates the current short-lived token and records the time against that token. Replacement starts a fresh check. Revocation disables the agent and expires outstanding approvals.
3. **Tool execution** is a separate action. Python and REST clients can request a registered tool. Only the gateway can confirm a policy decision, and an allowed decision alone does not establish that a business task succeeded.

## n8n account discovery

Each owner can link one n8n workspace per organization. The gateway uses an encrypted API key to read `GET /api/v1/workflows`, follows cursors and retains only IDs, names and status flags. It discards workflow definitions. The browser receives summaries and the saved selection, never the stored API key. Refresh replaces the catalog only after all pages succeed.

Selections map workflow IDs to optional department IDs. A revision prevents stale tabs from overwriting newer changes. Renames retain their selections. Missing selected IDs remain visible as unavailable until explicitly removed. Disconnect removes the account and its saved selection. The audit trail records account and selection changes. Discovery issues no agent tokens.

## Coverage levels

| Level | Evidence required |
| --- | --- |
| Discovered | Provider inventory identifies the agent or workflow |
| Monitored | Agentic receives execution events linked to the identity and run |
| Governed | Each covered action passes through gateway policy, approval and audit, and the workflow has no independent business credentials for that action |

Linked n8n workflows qualify as discovered. Manually registered clients show their token contact status separately. A successful check-in alone qualifies for none of these coverage labels.

## Connectors

| Connector | Purpose | Security notes |
|-----------|---------|----------------|
| HTTP API | Call REST/JSON endpoints | Allowlist, no private IP ranges, no redirects by default (SSRF protection) |
| PostgreSQL | Read-only parameterized queries | Read-only default, parameterized queries only |
| SMTP | Send email | Policy-evaluated before send, approval for high-risk |
| Playwright MCP | Browser automation via MCP | Routed through MCP proxy, tool discovery with policy enforcement, full audit |

## MCP Proxy

The existing proxy forwards MCP calls to registered upstream servers. Exposing Agentic itself as an MCP server and adding a guided configuration screen are separate roadmap items.

## Secure Execution Gateway

The gateway evaluates identity, permissions and policy before allowing, denying or requesting approval for a routed call. Native connectors can use scoped credential leases. The n8n test template sends a check-in only.

## Links

- [[../control-plane|Control plane]]
- [[../../../planning/product/capabilities|Product capabilities]]
