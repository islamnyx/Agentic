# Product — MVP

## Revised MVP: Agentic — Independent Control Plane

The MVP is not a place to build agents. It is a narrow, focused control plane that governs agents regardless of where they were built.

Build first (narrow, sellable) — the Q4 flow end to end: register agents from any provider or framework, organize them into departments, connect them to business systems through the Secure Execution Gateway, and monitor them from the Control Center:

1. **Agent Registry** — Discover and register agents from supported frameworks (OpenAI, Claude, Gemini, n8n, MCP, custom-built).
2. **Agent Identity and Access** — Distinct identity, credentials, and permissions for every registered agent.
3. **Departments & Teams** — Assign agents to departments with responsibilities and access permissions; cross-department access governed by policy.
4. **Secure Execution Gateway + Integration Hub** — Control tool calls to protected business systems (CRM, ERP, databases, email, internal APIs). Allow, deny, or request approval.
5. **Unified Audit and Monitoring** — Show what every supported agent did (completed tasks, pending approvals, failures, security events), which policies applied, and what happened.
6. **Integration SDK** — A straightforward way for developers to connect their existing agents.

Build later (once customers demonstrate need):

- Visual Agent Studio
- Advanced orchestration
- Company Brain as a knowledge repository (deprioritized vs. governance)

## MVP capabilities

| Capability | Description |
|------------|-------------|
| Agent Registry | Register agents from OpenAI, Claude, Gemini, n8n, MCP, and custom-built solutions |
| Agent Identity & Access | Scoped identity and credentials; short-lived tokens; agents never receive real secrets |
| Departments & Teams | Agents assigned to departments/teams with scoped permissions; cross-department calls require policy approval |
| Secure Execution Gateway | Policy-enforced interception of tool calls; allow / deny / require_approval |
| Integration Hub | Connectors to CRM, ERP, databases, email, and internal APIs, routed through the gateway |
| Unified Audit | Hash-chained, tamper-evident audit trail across all providers; verify CLI |
| Integration SDK | SDK + APIs to connect existing agents to the Agentic control plane |

## Expected outcome (Q5) the MVP is measured against

Successful adoption of AI agents as an integrated part of daily operations: less repetitive manual work, AI adoption across multiple departments, simpler integration with existing business systems, better coordination and visibility, less dependence on disconnected tools, and better control, security, and accountability — so businesses can scale their use of AI agents as their needs evolve. See [[capabilities]] and [[../../technical/mvp-criteria]].

## What we intentionally do NOT build in MVP

- Visual Agent Studio (deferred — not the differentiator)
- Agent orchestration engine (deferred — customers already have n8n/LangGraph/etc.)
- Company Brain as a primary knowledge product (deprioritized)

## Links

- Parent: [[Index]]
- Architecture: [[../architecture/control-plane]], [[../architecture/execution-layer]]
- Technical criteria: [[../../technical/mvp-criteria]]
