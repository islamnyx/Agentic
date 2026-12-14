# Architecture — Business Outcome Dashboards

Dashboards show business owners, executives, and department managers business results, not just technical logs — the visibility half of the expected outcome (Q5): less repetitive manual work, coordination across AI-powered workflows, and control/security/accountability made measurable. Managers and administrators track completed tasks, review pending approvals, and manage permissions from these views.

## Metrics

- Work completed by agents
- Money saved or revenue generated, where measurable
- Pending approvals
- Failed tasks
- Security incidents
- Agent costs

## Components

- **dashboard_metrics** — aggregated business metrics per organization/department
- **security_incidents** — recorded security events feed the Control Center
- **agent_costs** — per-agent and per-department cost tracking
- **Control Center pages** — approvals, monitoring, costs, security view for owners, executives, department managers, and IT/security teams

## Design principle

Business owners need to understand business outcomes. Metrics are computed from audit_events, approvals, tool_calls, and agent_costs, not from LLM logs.

## Links

- Parent: [[modules]]
- Strategy: [[../../../../planning/product/capabilities]]
- Observability: [[observability]]
