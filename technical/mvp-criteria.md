# MVP Acceptance Criteria

- Agent registered from any supported provider/framework (OpenAI, Claude, Gemini, n8n, MCP, custom-built), scoped identity with full delegation chain (human → agent → session), revoked in seconds.
- Agent organized into a department with assigned identity, responsibilities, and access permissions; cross-department access denied without explicit policy approval.
- No tool call reaches a business system without a logged policy decision.
- Agents never receive real credentials; all secrets brokered via gateway with envelope encryption.
- MCP tool calls governed with same policy enforcement as native connectors.
- High-risk actions pause for a human; approval bound to exact parameters and visible with full context (Slack/console).
- Audit log uses hash-chained entries with signed roots; verification CLI/tool detects tampering.
- Delegation chain provably recorded for every action (who authorized what).
- Demo prompt-injection attack blocked, report shows why with full audit trail.
- Deploys with one command on customer's own machine.
- Company Brain knowledge item access enforced by per-item ACLs (sales agent cannot read HR/finance items).
- Department-scoped agent registration enforced; cross-department calls require policy approval.
- Business dashboard shows work completed, pending approvals, failed tasks, security incidents, and agent costs.
- Agent performs a real task in an existing business system (CRM/ERP/internal API via HTTP connector, database via PostgreSQL connector, or email via SMTP) through the gateway, without ever holding real credentials.

## Expected outcome (Q5) — evidence at MVP

The MVP demonstrates, rather than merely claims, the expected outcome ([[../planning/Problem]], [[../planning/product/capabilities]]):

- **Reduced repetitive manual work / operational efficiency** — agent completes real department tasks via connectors (above); dashboard reports work completed and money saved/revenue where measurable.
- **AI adoption across multiple departments** — department-scoped registration and policy enforced for agents in more than one department.
- **Simpler integration with existing business systems** — one gateway/connector pattern for CRM, ERP, databases, email, and internal APIs, regardless of agent framework.
- **Coordination and visibility** — Control Center shows activities, completed tasks, pending approvals, failures, and security events in one place.
- **Less dependence on disconnected tools** — a single policy set, identity system, and audit trail apply across providers (OpenAI, Claude, Gemini, n8n, MCP, custom).
- **Control, security, accountability** — every sensitive action policy-evaluated, human-approved when required, and recorded in the delegation-chain audit trail.
- **Scalable adoption** — new agents/providers/departments onboard via the Integration SDK without changing the governance model; deployment is cloud, customer-controlled, or private.

## Links

- Validated by: [[phases/phase-8]]
- Required by: [[../../planning/go-to-market/phases]]
