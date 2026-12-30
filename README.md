![Agentic](Brand%20Identity/v2/logos/agentic-ink.svg)

[![CI](https://github.com/islamnyx/Agentic/actions/workflows/ci.yml/badge.svg)](https://github.com/islamnyx/Agentic/actions/workflows/ci.yml)

# Agentic

**Your agents. Your rules.**

The independent Agent Control Plane — one unified platform to connect, organize, govern, and monitor AI agents across every provider and framework. You don't need to replace OpenAI, Claude, Gemini, n8n, MCP, or custom-built agents. Agentic gives you one place to control what they can access, what they can do, and which actions require a human's approval — from a single centralized environment.

> Keep the final say. Set limits for AI agents and choose which actions need your approval.

---

## Table of contents

- [The problem](#the-problem)
- [The solution](#the-solution)
- [How it works](#how-it-works)
- [Key capabilities](#key-capabilities)
- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Quickstart](#quickstart)
- [Local development](#local-development)
- [Using the gateway](#using-the-gateway)
- [Core API](#core-api)
- [Project status](#project-status)
- [Security principles](#security-principles)
- [Documentation](#documentation)
- [Testing](#testing)
- [Contributing](#contributing)
- [License](#license)

---

## The problem

Businesses increasingly see the potential of AI agents to automate tasks and improve productivity across sales, HR, finance, accounting, customer service, and operations. But integrating agents into actual business operations is hard: companies rely on disconnected AI platforms, automation tools, and software systems, making agents difficult to deploy, organize, connect, and manage across departments.

The result: experimentation with individual agents, instead of adoption as an integrated part of daily operations — and once agents can read data and take actions, nobody can answer *what can this agent touch, what did it actually do, and who is accountable if it goes wrong?*

Our initial target market is **medium-sized businesses in Algeria** (distribution & wholesale, manufacturing, financial & accounting services, customer service, technology companies). Stakeholders include business owners, executives, department managers, CTOs, IT directors, and the employees responsible for operations and digital transformation.

> Full statement: [planning/Problem.md](planning/Problem.md) · Strategy map: [planning/Index.md](planning/Index.md)

---

## The solution

**Agentic** — the independent Agent Control Plane.

Agentic is a unified platform that helps businesses integrate, organize, and manage AI agents across their departments and business operations:

- Connect agents built using **different providers and frameworks** (OpenAI, Claude, Gemini, n8n, MCP, custom-built) — no rip-and-replace.
- Organize agents by **department**, with identities, responsibilities, and access permissions.
- Connect agents to **existing business systems** — CRM, ERP, databases, email, internal APIs.
- Monitor activities and performance centrally, under **company-wide access management, security policies, human approvals, and activity monitoring**.

Security is enforced outside the language model — never rely on an agent's prompt for access control. The control plane intercepts and authorizes sensitive tool calls before they reach business systems, no matter which framework built the agent.

> Vision: [planning/company/vision.md](planning/company/vision.md) · Positioning: independent operating and control layer for agents built anywhere.

---

## How it works

1. **Register & integrate agents** from any provider or framework, each with a scoped identity.
2. **Organize into departments** — assign responsibilities and access permissions per department/team.
3. **Connect to business systems** (CRM, ERP, databases, email, internal APIs) through the Secure Execution Gateway.
4. **Monitor from the Control Center** — activities, completed tasks, pending approvals, failures, security events, costs.
5. **Govern every sensitive action** — the security layer evaluates actions against organizational policies and pauses for human approval when required.

Per-request, the gateway authenticates the agent, builds a delegation chain (human → agent → session), evaluates policy with OPA (`allow` / `deny` / `require_approval`), brokers short-lived credentials (agents never see real secrets), executes via connectors, and records everything in a hash-chained, tamper-evident audit log. Details: [technical/request-flow.md](technical/request-flow.md).

---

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

Source: [planning/product/capabilities.md](planning/product/capabilities.md)

---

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

---

## Repository structure

```
Agentic/
├── README.md                      # this file
├── docker-compose.yml             # postgres + opa + gateway (one-command stack)
├── console/                       # owner Control Center (Next.js / TypeScript)
├── gateway/                       # the Agentic gateway service (Python / FastAPI)
│   ├── gateway/
│   │   ├── api/v1/                # REST API: agents, tools, departments, approvals,
│   │   │                          # audit, knowledge, metrics, secrets, MCP, auth
│   │   ├── connectors/            # HTTP, PostgreSQL, SMTP, Playwright MCP
│   │   ├── core/                  # policy (OPA), credential broker, audit, security
│   │   ├── mcp/                   # MCP proxy
│   │   └── models/                # SQLAlchemy models (agents, departments, audit, …)
│   ├── alembic/                   # database migrations
│   ├── policies/                  # OPA Rego policies (allow, department, knowledge)
│   ├── schemas/                   # policy-input JSON schema (gateway ⇄ OPA contract)
│   └── tests/                     # pytest suite (test_phase1 … test_phase7, smoke, tools)
├── sdk/                           # client SDKs (Python)
├── adr/                           # architecture decision records
├── planning/                      # company & product strategy (problem, vision, GTM, MVP)
├── technical/                     # technical plan (architecture, phases, security, todo)
├── Brand Identity/                # brand kit, voice guide, logos, design tokens
└── .github/workflows/ci.yml       # CI: pytest against PostgreSQL
```

---

## Quickstart

**Prerequisite:** Docker with Docker Compose.

```bash
git clone git@github.com:islamnyx/Agentic.git
cd Agentic
docker compose up --build
```

Compose starts four services and runs database migrations automatically.

| Service | URL | Notes |
|---------|-----|-------|
| Control Center | <http://localhost:3000> | Owner sign-in and an interactive demo |
| Gateway (FastAPI) | <http://localhost:8000> | API docs at <http://localhost:8000/docs> |
| PostgreSQL 16 | `localhost:5432` | db/user/password: `gateway` (dev defaults) |
| OPA policy engine | <http://localhost:8181> | `openpolicyagent/opa:0.68.0` |

Open the [Control Center](http://localhost:3000) and choose **Explore demo workspace** to try the controls with sample data. For live access, create an organization and its first owner, then sign in with that owner's email and password. See the [console guide](technical/phases/phase-7.md) for details.

Check gateway health:

```bash
curl http://localhost:8000/health
# {"status":"ok"}
```

> ⚠️ The Compose file ships development defaults (`SECRET_KEY=dev-secret-change-me`, `gateway/gateway` database password). Override them before any non-local use.

### Integration Hub

Open [Integrations in demo mode](http://localhost:3000/#demo-integrations) and choose **Connect n8n → Connect sample account**. With a live owner login, enter your n8n workspace address and API key, choose **Find my workflows**, then select workflows and save. Agentic lists the workflows your key can see. No exports or code are required. Review the saved selection in **My connections** or **Agents**. Workflows continue to run in n8n. Only actions routed through Agentic receive gateway enforcement.

Set a stable private gateway `SECRET_KEY` before connecting live accounts. For self-hosted networking, API permissions and manual n8n, Python or REST check-ins, see the [setup guide](technical/phases/integration-hub.md) and [Python SDK](sdk/python/README.md).

---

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

To develop the console or explore the demo independently, use Node.js 24 in a separate terminal from the repository root.

```bash
cd console
npm ci
npm run dev
```

The console uses `http://127.0.0.1:8000` for the gateway by default. Set `GATEWAY_URL` on the Next.js server to change it.

---

## Using the gateway

### Local setup and authentication

Use the interactive API at [/docs](http://localhost:8000/docs) on a trusted development machine. Keep this build on loopback. The first account for an empty organization is created without a prior identity check.

For registry changes, set `OPERATOR_KEY` to a random, private value before starting the gateway. Send it in the `X-Operator-Key` header on `POST /v1/tools/` and `POST /v1/session-rules`. Both endpoints affect the entire installation and are disabled without the key. Agents can list tools in their scopes without seeing connector configuration. Keep this key separate from `SECRET_KEY` and out of agent prompts and source control.

1. Create an organization with `POST /v1/agents/organizations`. Register its first user through `POST /v1/agents/users` with the organization ID, email, password and `role` set to `admin`. Further users, department management and knowledge grants require that organization's administrator.
2. Use HTTP Basic with the owner's email and password for agent registration, listing, token issuance, revocation, activity and approval review. Supply the matching owner and organization IDs when registering an agent. Use TLS outside local development.
3. Send `{"agent_id":"<uuid>","session_id":"<unique-run-id>"}` to `POST /v1/auth/login` as the owner. Login rotates the agent's previous token. Omit the session ID to keep using the agent's default session. Tokens issued before this change must be replaced.
4. Give the agent only its bearer token. Keep the owner credentials in the trusted client. Use the same session ID on renewal to preserve provenance. An invocation that specifies a different session ID is rejected.
5. When a call returns HTTP 409, the owner can inspect `GET /v1/approvals/pending` and submit `POST /v1/approvals/{id}/approve` or `/deny`. Retry the original request after approval. Changing its parameters or trust context requires a fresh decision.

See the [session policy walkthrough](technical/phases/phase-6.md) for the acceptance test.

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

---

## Core API

Base path: `/v1` (interactive docs: `/docs`). Health check: `GET /health`.

| Area | Endpoints |
|------|-----------|
| Agents & identity | `/agents`, `/agents/organizations`, `/agents/users`, `/auth` |
| Session context | `/sessions`, `/sessions/{session_id}`, `/labels`, `/session-rules` |
| Activity | `GET /activity` with optional `agent_id`, `decision`, `limit` and `offset` |
| Tools & execution | `/tools`, `/tools/{tool}/invoke` |
| Departments | `/departments` |
| Approvals | approval queue & decisions (exact-parameter-bound, expiring, single-use) |
| Audit | hash-chained audit log, signed roots, verify/export/anchor |
| Knowledge | `/knowledge` — Company Brain items with per-item ACLs |
| Metrics | business metrics: work completed, pending approvals, failures, security incidents, agent costs |
| Secrets & sessions | `/secrets`, `/session-context` |
| MCP | MCP proxy routes (policy-enforced tool discovery, full audit) |

See [technical/request-flow.md](technical/request-flow.md) for the end-to-end request lifecycle.

---

## Tech stack

| Component | Choice |
|-----------|--------|
| Gateway backend | Python 3.12+ · FastAPI · Pydantic v2 · SQLAlchemy 2.0 (async) · Alembic |
| Database | PostgreSQL 16 |
| Policy engine | Open Policy Agent (OPA) 0.68 — Rego policies as a sidecar over REST |
| MCP | JSON-RPC proxy in-gateway; Playwright MCP for browser automation |
| Observability | OpenTelemetry (traces, metrics, costs) |
| Deployment | Docker Compose — self-hostable from day one |
| Control Center | Next.js, React, TypeScript and Tailwind CSS |

---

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
| 7 | Agentic Control Center console | Owner console and Integration Hub with n8n workflow discovery, manual check-in, Python SDK and REST. Additional adapters and business reporting remain open. |
| 8 | Red-team hardening, pen-test, demo | 📋 Planned |

Agent Studio (visual agent builder) and a bespoke orchestration engine are intentionally **deferred post-MVP** — Agentic governs agents built anywhere; it doesn't need to be where they're built. MVP acceptance criteria: [technical/mvp-criteria.md](technical/mvp-criteria.md).

---

## Security principles

- **Enforce outside the model.** The LLM proposes; the gateway decides. Never rely on a prompt for access control.
- **Default deny, fail closed.** Missing policy or a down policy engine blocks the action.
- **Credential brokering.** Agents hold only short-lived tokens; real secrets stay in the gateway (envelope encryption).
- **No bypass.** Protected actions must pass through the Secure Execution Gateway — no direct credentials or alternate integrations.
- **Accountability.** Every action records a delegation chain (human → agent → session) in a tamper-evident, hash-chained audit log.
- **Tenant & department isolation.** Row-level scoping; cross-department calls require explicit policy approval.

Threat model & mitigations: [technical/security-engine.md](technical/security-engine.md) · Ground rules: [technical/ground-rules.md](technical/ground-rules.md) · Architecture decisions: [adr/](adr/)

---

## Documentation

| Document | Contents |
|----------|----------|
| [planning/Index.md](planning/Index.md) | Company & product strategy map |
| [planning/Problem.md](planning/Problem.md) | Problem Statement & Proposed Solution (Q1–Q6) |
| [planning/company/vision.md](planning/company/vision.md) | Vision, mission, positioning |
| [planning/product/capabilities.md](planning/product/capabilities.md) | Differentiators & expected outcome |
| [planning/market/target-market.md](planning/market/target-market.md) | Initial target market & stakeholders |
| [planning/product/mvp.md](planning/product/mvp.md) | MVP scope |
| [technical/Index.md](technical/Index.md) | Technical plan & Q4 traceability |
| [technical/architecture/](technical/architecture/) | Control plane, execution layer, modules |
| [technical/phases/](technical/phases/) | Implementation phases 0–8 |
| [technical/todo.md](technical/todo.md) | MVP task checklist |
| [technical/mvp-criteria.md](technical/mvp-criteria.md) | Acceptance criteria |
| [Brand Identity/voice.md](Brand Identity/voice.md) | Brand voice and sample copy |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Coding standards, testing, git conventions |

**Audience guide:** reviewers/evaluators → `planning/Problem.md`; developers → `technical/Index.md` + this README; security reviewers → `technical/security-engine.md` + `adr/`.

---

## Testing

```bash
# Local tests from the repository root
cd gateway
python -m pytest

# Lint
ruff check gateway tests
```

CI runs Python 3.12 with an 80% coverage threshold, applies migrations to PostgreSQL 16, and starts OPA 0.68. Most tests use isolated in-memory SQLite databases. The live invoice test runs when `GATEWAY_TEST_POSTGRES_URL` points at a fresh, migrated, disposable database and OPA is running. It creates test accounts and tools. Never point it at customer data. The Rego tests also run directly in the pinned OPA image.

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full standards. In short:

- Python 3.12+, Ruff (line-length 100), Pydantic v2, async throughout, type hints on public functions.
- Every feature needs tests (`gateway/tests/test_<module>.py`); every schema change needs an Alembic migration.
- Secrets never logged or committed; default-deny; tenant ID in every query.
- Conventional commits (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`); PR review required; ADR for architectural decisions.

---

## License

No license file has been added yet — all rights reserved by the project owners until one is published.
