# Architecture — Observability

Unified cross-provider observability: one audit trail and metrics view for agent activity regardless of which framework built the agent.

This is the unified monitoring and accountability surface (Q6) behind the Agentic Control Center: managers and administrators monitor agent activities, track completed tasks, review pending approvals, and see failures and security events — in one place, across OpenAI, Claude, Gemini, n8n, MCP, and custom-built agents, instead of disconnected per-platform logs.

## Components

- Hash-chained tamper-evident audit log with Ed25519-signed roots
- Verify CLI to detect tampering
- External hash anchoring (append-only anchor log)
- OpenTelemetry tracing and metrics (logs, traces, costs)
- Business metrics tables: dashboard_metrics, security_incidents, agent_costs

## Design principle

Observability is provider-agnostic. A company using OpenAI, Gemini, Claude, n8n, and custom agents sees one unified audit trail, not separate logs per platform.

## Links

- Parent: [[modules]]
- Strategy: [[../../../../planning/architecture/modules]]
