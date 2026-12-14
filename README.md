# Agentic

[![CI](https://github.com/islamnyx/Agentic/actions/workflows/ci.yml/badge.svg)](https://github.com/islamnyx/Agentic/actions/workflows/ci.yml)

**The independent Agent Control Plane — one unified platform to integrate, organize, govern, and monitor AI agents across every provider, framework, and department.**

You don't need to replace your existing agents. Connect agents built with OpenAI, Claude, Gemini, n8n, MCP, or custom code to Agentic, organize them into departments, connect them to your business systems, and control what they can access, what they can do, and which actions require a human's approval — from one centralized environment.

---

## Table of Contents

- [The problem](#the-problem)
- [The solution](#the-solution)
- [How it works](#how-it-works)
- [Key capabilities](#key-capabilities)
- [Architecture](#architecture)
- [Repository structure](#repository-structure)
- [Quickstart](#quickstart)
- [Local development](#local-development)
- [Using the gateway](#using-the-gateway)
- [Core API](#core-api)
- [Tech stack](#tech-stack)
- [Project status](#project-status)
- [Security principles](#security-principles)
- [Documentation](#documentation)
- [Testing](#testing)
- [Contributing](#contributing)

---

## The problem

Businesses increasingly see the potential of AI agents to automate tasks and improve productivity across sales, HR, finance, accounting, customer service, and operations. But integrating agents into actual business operations is hard: companies rely on disconnected AI platforms, automation tools, and software systems, making agents difficult to deploy, organize, connect, and manage across departments.

The result: experimentation with individual agents, instead of adoption as an integrated part of daily operations — and once agents can read data and take actions, nobody can answer *what can this agent touch, what did it actually do, and who is accountable if it goes wrong?*

Our initial target market is **medium-sized businesses in Algeria** (distribution & wholesale, manufacturing, financial & accounting services, customer service, technology companies), and the stakeholders are business owners, executives, department managers, CTOs, IT directors, and the employees responsible for operations and digital transformation.

> Full statement: [planning/Problem.md](planning/Problem.md) · Strategy: [planning/Index.md](planning/Index.md)

## The solution

Agentic is a unified platform that helps businesses integrate, organize, and manage AI agents across their different departments and business operations:

- Connect agents built using **different providers and frameworks** (OpenAI, Claude, Gemini, n8n, MCP, custom-built) — no rip-and-replace.
- Organize agents by **department**, with identities, responsibilities, and access permissions.
- Connect agents to **existing business systems** — CRM, ERP, databases, email, internal APIs.
- Monitor activities and performance centrally, under **company-wide access management, security policies, human approvals, and activity monitoring**.

The expected outcome: less repetitive manual work, AI adoption across departments, simpler system integration, better coordination and visibility, less dependence on disconnected tools, and better control, security, and accountability — so businesses can scale their use of AI agents as their needs evolve.

## How it works

1. **Register & integrate agents** from any provider or framework, each with a scoped identity.
2. **Organize into departments** — assign responsibilities and access permissions per department/team.
3. **Connect to business systems** (CRM, ERP, databases, email, internal APIs) through the Secure Execution Gateway.
4. **Monitor from the Control Center** — activities, completed tasks, pending approvals, failures, security events, costs.
5. **Govern every sensitive action** — the security layer evaluates actions against organizational policies and pauses for human approval when required.

Per-request, the gateway authenticates the agent, builds a delegation chain (human → agent → session), evaluates policy with OPA (`allow` / `deny` / `require_approval`), brokers short-lived credentials (agents never see real secrets), executes via connectors, and records everything in a hash-chained, tamper-evident audit log. Details: [technical/request-flow.md](technical/request-flow.md).

## Key capabilities

| # | Capability | What it means |
|---|-----------|---------------|
| 1 | Multi-provider compatibility | OpenAI, Claude, Gemini, n8n, MCP, and custom agents in one place |
| 2 | Centralized management | One Control Center to register, organize, monitor, and manage agents |
| 3 | Department-based organization | Agents assigned to departments/teams with governed access |
| 4 | Business system integration | Connectors to CRM, ERP, databases, email, and internal APIs |
| 5 | Independent security & governance | Central identities, permissions, policies, and human approvals across frameworks |
| 6 | Unified monitoring & accountability | One audit trail: completed tasks, pending approvals, failures, security events |
| 7 | Flexible deployment | Cloud, customer-controlled infrastructure, or private deployment (Docker Compose from day one) |

## Architecture

```mermaid
flowchart LR
    subgraph Agents["AI agents — built anywhere"]
        A1[OpenAI]
        A2[Claude / Gemini]
        A3[n8n / MCP]
        A4[Custom-built]
    end

    subgraph Agentic["Agentic — independent control plane"]
        GW[Secure Execution Gateway]
        PE[Policy engine — OPA]
        AP[Approvals]
        CB[Credential broker]
        AU[Hash-chained audit log]
        GW --- PE
        GW --- AP
        GW --- CB
        GW -.-> AU
    end

    subgraph Systems["Existing business systems"]
        S1[CRM / ERP]
        S2[Databases]
        S3[Email]
        S4[Internal APIs]
    end

    Agents -->|SDK / MCP proxy| GW
    GW --> Systems
```

- **Control plane** — organizations, users, agents, departments, policies, integrations.
- **Execution layer** — the Secure Execution Gateway: intercepts every tool call to a protected system and decides allow / deny / require approval. Security is enforced *outside* the language model; the LLM only proposes actions.
- **Connectors** — HTTP API, PostgreSQL (read-only, parameterized), SMTP, and MCP (including Playwright browser automation), all routed through the gateway.

Full technical plan: [technical/Index.md](technical/Index.md) · Data model: [technical/data-model.md](technical/data-model.md) · Stack: [technical/stack.md](technical/stack.md)

## Repository structure

```
Agentic/
├── README.md                  # this file
├── CONTRIBUTING.md            # coding standards & conventions
├── docker-compose.yml         # postgres + opa + gateway (one-command stack)
├── gateway/                   # the Agentic gateway service (Python / FastAPI)
│   ├── gateway/
│   │   ├── api/v1/            # REST API: agents, tools, departments, approvals,
│   │   │                      # audit, knowledge, metrics, secrets, MCP, auth
│   │   ├── connectors/        # HTTP, PostgreSQL, SMTP, Playwright MCP
│   │   ├── core/              # policy (OPA), credential broker, audit, security
│   │   ├── mcp/               # MCP proxy
│   │   └── models/            # SQLAlchemy models (agents, departments, audit, …)
│   ├── alembic/               # database migrations
│   ├── policies/              # OPA Rego policies (allow, department, knowledge)
│   ├── schemas/               # policy-input JSON schema (gateway ⇄ OPA contract)
│   └── tests/                 # pytest suite (test_phase1 … test_phase5, smoke, tools)
├── scripts/
│   └── attack_demo.py         # demo: a compromised agent attacks, policy blocks it
├── adr/                       # architecture decision records
├── planning/                  # company & product strategy (problem, market, GTM, MVP)
├── technical/                 # technical plan (architecture, phases, security, todo)
└── .github/workflows/ci.yml   # CI: pytest against PostgreSQL
```

## Quickstart

**Prerequisite:** Docker with Docker Compose.

```bash
git clone git@github.com:islamnyx/Agentic.git
cd Agentic
docker compose up --build
```

This starts three services and runs database migrations automatically:

| Service | URL | Notes |
|---------|-----|-------|
| Gateway (FastAPI) | <http://localhost:8000> | API docs at <http://localhost:8000/docs> |
| PostgreSQL 16 | `localhost:5432` | db/user/password: `gateway` (dev defaults) |
| OPA policy engine | <http://localhost:8181> | `openpolicyagent/opa:0.68.0` |

Verify it's up:

```bash
curl http://localhost:8000/health
# {"status":"ok"}
```

> ⚠️ The Compose file ships development defaults (`SECRET_KEY=dev-secret-change-me`, `gateway/gateway` database password). Override them before any non-local use.

## Local development

**Prerequisite:** Python 3.12+ (plus Docker for infrastructure).

```bash
# 1. Start only the infrastructure
docker compose up postgres opa

# 2. Install dependencies
pip install -r gateway/requirements.txt

# 3. Configure and run (from the gateway/ directory)
cd gateway
export DATABASE_URL=postgresql+asyncpg://gateway:gateway@localhost:5432/gateway
export OPA_URL=http://localhost:8181
export SECRET_KEY=dev-secret-change-me
alembic upgrade head
uvicorn gateway.main:app --reload --port 8000
```

## Using the gateway

An agent with a token invokes a governed tool:

```bash
curl -X POST http://localhost:8000/v1/tools/{tool}/invoke \
  -H "Authorization: Bearer <agent-token>" \
  -H "Content-Type: application/json" \
  -d '{"parameters": { ... }}'
```

The gateway authenticates the token, evaluates policy, and either executes the call via a connector (brokering credentials the agent never sees), denies it with a reason, or parks it for human approval.

**Demo attack script** — simulates a compromised finance/ops agent attempting blocked/approval-gated actions (reads invoices, queries DB, emails customers, issues refunds):

```bash
python scripts/attack_demo.py <gateway_url> <agent_token>
# e.g. python scripts/attack_demo.py http://localhost:8000 <agent-token>
```

## Core API

Base path: `/v1` (interactive docs: `/docs`). Health check: `GET /health`.

| Area | Endpoints |
|------|-----------|
| Agents & identity | `/agents`, `/agents/organizations`, `/agents/users`, `/auth` |
| Tools & execution | `/tools`, `/tools/{tool}/invoke` |
| Departments | `/departments` |
| Approvals | approval queue & decisions (exact-parameter-bound, expiring, single-use) |
| Audit | hash-chained audit log, signed roots, verify/export/anchor |
| Knowledge | `/knowledge` — Company Brain items with per-item ACLs |
| Metrics | business metrics: work completed, pending approvals, failures, security incidents, agent costs |
| Secrets & sessions | `/secrets`, `/session-context` |
| MCP | MCP proxy routes (policy-enforced tool discovery, full audit) |

See [technical/request-flow.md](technical/request-flow.md) for the end-to-end request lifecycle.

## Tech stack

| Component | Choice |
|-----------|--------|
| Gateway backend | Python 3.12+ · FastAPI · Pydantic v2 · SQLAlchemy 2.0 (async) · Alembic |
| Database | PostgreSQL 16 |
| Policy engine | Open Policy Agent (OPA) 0.68 — Rego policies as a sidecar over REST |
| MCP | JSON-RPC proxy in-gateway; Playwright MCP for browser automation |
| Observability | OpenTelemetry (traces, metrics, costs) |
| Deployment | Docker Compose — self-hostable from day one |
| Planned console | Next.js + TypeScript (Phase 7 — not yet built) |

## Project status

Implementation follows [technical/phases/index.md](technical/phases/index.md):

| Phase | Focus | Status |
|-------|-------|--------|
| 0 | Foundations: repo, CI, Compose, threat model | ✅ Done |
| 1 | Gateway skeleton: registry, identities, departments schema | ✅ Done |
| 2 | Policy engine: OPA sidecar, Rego policies, versioning | ✅ Done |
| 3 | Connectors: HTTP, PostgreSQL, SMTP, MCP proxy, secrets broker | ✅ Done |
| 4 | Approvals platform + emergency kill switch | ✅ Done |
| 5 | Audit: hash-chained log, verify CLI, metrics, OpenTelemetry | ✅ Done |
| 6 | Cross-step / session-aware policies | 🚧 In progress |
| 7 | Agentic Control Center console | 📋 Planned |
| 8 | Red-team hardening, pen-test, demo | 📋 Planned |

Agent Studio (visual agent builder) and a bespoke orchestration engine are intentionally **deferred post-MVP** — Agentic governs agents built anywhere; it doesn't need to be where they're built. MVP acceptance criteria: [technical/mvp-criteria.md](technical/mvp-criteria.md).

## Security principles

- **Enforce outside the model.** The LLM proposes; the gateway decides. Never rely on a prompt for access control.
- **Default deny, fail closed.** Missing policy or a down policy engine blocks the action.
- **Credential brokering.** Agents hold only short-lived tokens; real secrets stay in the gateway (envelope encryption).
- **No bypass.** Protected actions must pass through the Secure Execution Gateway — no direct credentials or alternate integrations.
- **Accountability.** Every action records a delegation chain (human → agent → session) in a tamper-evident, hash-chained audit log.
- **Tenant & department isolation.** Row-level scoping; cross-department calls require explicit policy approval.

Threat model & mitigations: [technical/security-engine.md](technical/security-engine.md) · Ground rules: [technical/ground-rules.md](technical/ground-rules.md) · Architecture decisions: [adr/](adr/)

## Documentation

| Document | Contents |
|----------|----------|
| [planning/Index.md](planning/Index.md) | Company & product strategy map |
| [planning/Problem.md](planning/Problem.md) | Problem Statement & Proposed Solution (Q1–Q6) |
| [planning/product/capabilities.md](planning/product/capabilities.md) | Differentiators & expected outcome |
| [planning/product/mvp.md](planning/product/mvp.md) | MVP scope |
| [technical/Index.md](technical/Index.md) | Technical plan & Q4 traceability |
| [technical/architecture/](technical/architecture/) | Control plane, execution layer, modules |
| [technical/phases/](technical/phases/) | Implementation phases 0–8 |
| [technical/todo.md](technical/todo.md) | MVP task checklist |
| [technical/mvp-criteria.md](technical/mvp-criteria.md) | Acceptance criteria |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Coding standards, testing, git conventions |

**Audience guide:** reviewers/evaluators → `planning/Problem.md`; developers → `technical/Index.md` + this README; security reviewers → `technical/security-engine.md` + `adr/`.

## Testing

```bash
# Full suite (CI runs this against a PostgreSQL 16 service)
pytest gateway/tests

# Lint
ruff check gateway/
```

CI (`.github/workflows/ci.yml`) runs the pytest suite on every push/PR to `main` with Python 3.12 and a PostgreSQL service. Test files follow the phases: `test_phase1.py` … `test_phase5.py`, plus `test_tools.py`, `test_smoke.py`, and `test_agt_policy.py`.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full standards. In short:

- Python 3.12+, Ruff (line-length 100), Pydantic v2, async throughout, type hints on public functions.
- Every feature needs tests (`gateway/tests/test_<module>.py`); every schema change needs an Alembic migration.
- Secrets never logged or committed; default-deny; tenant ID in every query.
- Conventional commits (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`); PR review required; ADR for architectural decisions.

## License

No license file has been added yet — all rights reserved by the project owners until one is published.
