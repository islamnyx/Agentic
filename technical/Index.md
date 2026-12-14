# Agentic — Technical Plan

Agentic is the independent Agent Control Plane: a unified platform to integrate, organize, and manage AI agents across departments and business operations — one place to govern AI agents across every provider and framework, without being dependent on a single AI provider or framework. The technical plan is organized around the control plane, execution layer, and modules defined in the product strategy.

Problem addressed: [[../planning/Problem]] (Q1–Q2). Proposed solution: [[../planning/company/vision]] (Q3).

## How the solution works — technical traceability (Q4)

| Q4 step (broad terms) | Technical realization | Where |
|---|---|---|
| Register and integrate agents from different providers/frameworks (OpenAI, Claude, Gemini, n8n, MCP, custom-built) | Agent registry + scoped identity; Integration SDK/APIs onboarding existing agents | [[architecture/control-plane]], Phase 1, Phase 7 |
| Organize agents into departments with identities, responsibilities, and access permissions | `departments`, `teams`, `department_agents`; department-scoped policy | [[architecture/modules/departments]], Phases 1–2 |
| Connect agents to business systems (CRM, ERP, databases, email, internal APIs) | Integration Hub connectors (HTTP API, PostgreSQL, SMTP, MCP), all routed through the Secure Execution Gateway | [[architecture/modules/integration-hub]], Phase 3 |
| Managers/admins monitor activities, track completed tasks, review pending approvals, manage permissions in the Control Center | Approvals platform, audit/observability, business dashboards, Control Center console | [[architecture/modules/approvals]], [[architecture/modules/observability]], [[architecture/modules/dashboards]], Phases 4–5, 7 |
| Security/governance layer evaluates sensitive actions, enforces policies, allows human approval | Security Engine: OPA policy evaluation before sensitive actions, `allow` / `deny` / `require_approval`, credential brokering, tamper-evident audit | [[architecture/modules/security-engine]], [[security-engine]], Phases 2–5 |

Per-request enforcement is detailed in [[request-flow]]; acceptance is gated by [[mvp-criteria]].

## Contents

- [[architecture/control-plane]] — Independent control plane design
- [[architecture/execution-layer]] — Execution layer (Secure Execution Gateway) design
- [[architecture/modules/agent-studio]] — Agent Studio (deferred, post-MVP)
- [[architecture/modules/orchestration]] — Orchestration (deferred, post-MVP)
- [[architecture/modules/integration-hub]] — Integration Hub / Secure Execution Gateway
- [[architecture/modules/security-engine]] — Security Engine (core differentiator)
- [[architecture/modules/knowledge-base]] — Company Brain knowledge layer with ACLs (deprioritized)
- [[architecture/modules/departments]] — Departments & Teams with Agentic Security Layer
- [[architecture/modules/approvals]] — Reusable human-in-the-loop approval platform
- [[architecture/modules/dashboards]] — Business outcome dashboards
- [[architecture/modules/observability]] — Unified cross-provider observability
- [[architecture/modules/deployment]] — Deployment
- [[stack]] — Technology stack
- [[ground-rules]] — Ground rules
- [[data-model]] — Data model
- [[request-flow]] — Request flow
- [[security-engine]] — Security engine details
- [[phases]] — Implementation phases
- [[todo]] — MVP todo list
- [[mvp-criteria]] — MVP acceptance criteria

## Links

- Company & product strategy: [[../planning/Index]]
- Problem Statement & Proposed Solution: [[../planning/Problem]]
