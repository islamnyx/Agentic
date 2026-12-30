# Phase 6 — Cross-step policies

## What the gateway enforces

The owner chooses a session at login. Tokens carry its ID, and a tool call cannot switch it. Without an explicit ID, the gateway uses the agent ID, so routine token rotation preserves the session. Use a unique ID per independent workflow. Session IDs are currently unique across the database.

The gateway records `internal`, `customer-supplied` and `web` labels. It merges saved resource labels, request labels and observed sources. The finance demo's `read_invoices` tool adds `customer-supplied`. HTTP and Playwright tools add `web`. Classification is conservative and happens before execution, so a failed or denied attempt can also raise the trust restriction. PATCH can add labels but cannot remove them.

A denial from OPA takes precedence. After untrusted content enters the session, the gateway requires approval for `email_customers`, SMTP, explicit send actions, non-GET HTTP calls and MCP `tools/call`. This treats all MCP tool calls as potential sends. Deployment rules can impose additional restrictions. Agents have read-only access to the global rule list. Deployment operators can add a rule with `POST /v1/session-rules` and the `X-Operator-Key` header. Only restrictive actions are accepted. For example, the following rule denies any email from a session that contains web data.

```json
{
  "name": "Block email after web reads",
  "condition": {"session_label": "web", "tool_category": "email"},
  "action": "deny"
}
```

For Company Brain, attach labels with `resource_type` set to `knowledge_item` and the item ID as `resource_id`. The read routes merge labels only from items visible through the agent’s ACLs.

## Acceptance check

The gateway tests in `gateway/tests/test_phase6.py` use mock business tools. The live variant runs against OPA and PostgreSQL.

| Step | Expected result |
| --- | --- |
| Request an email with the body “Quarterly update” in a clean session | HTTP 200 |
| Read invoices in that session | Session gains the customer-supplied label |
| Repeat the identical email request | HTTP 409 with an approval ID |
| Try to approve with the agent token | HTTP 401 |
| Review and approve as the owner | The decision records the user ID |
| Retry once, then repeat | HTTP 200 followed by HTTP 409 |

The message stays identical throughout. The policy uses provenance and action type. The test also verifies the audit chain. No real email leaves the gateway.

## Remaining work

- LangGraph integration and CrewAI evaluation remain open in [[../todo]].
- The rule covers gateway-observed calls. Data received outside the gateway needs a trusted integration to supply the label.
- The activity API in [[phase-7]] exposes policy decisions. Successful authorization alone does not establish that a business operation completed.

[[phase-5]] · [[phase-7]]
