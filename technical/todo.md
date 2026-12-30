# MVP Todo List — Agentic (Independent Control Plane)

Agentic aims to let a company connect its existing AI agents, assign them to departments, control what they can do and see what they accomplished. See [[Index]], [[../planning/Problem]] and [[mvp-criteria]].

See [[#Integration Hub · Option C|Integration Hub progress and the guided demo]].

## Brand identity and pitch preparation

- [x] Keep the rising A and prepare editable SVG logos and transparent PNGs
- [x] Build the [[../Brand Identity/v2/README|monochrome identity proposal]] with a type system, artwork and messaging for owners and investors
- [x] Test four 16∶9 layouts on desktop and mobile and verify the exported PDFs
- [ ] Review the proposed headline and visual identity before applying them to the public site and console
- [x] Draft the nine-slide [[../PItch Deck/README|NSCS pitch]] around employees working alongside AI agents in an Algerian distributor
- [x] Create original Algiers and warehouse illustrations, add the Control Center demo and review the PDF layout
- [x] Illustrate disconnected departments on slide 2 and explain integration and oversight through a stock reservation example
- [x] Compare standalone assistants, workflow automation and custom software on slide 3 with three original scenes and short captions
- [x] Reveal Agentic on slide 4 with four employees, their AI companions and the rising A connecting the departments
- [x] Show the proposed users, decision-makers and payers at midsize distributors and wholesalers in Algiers on slide 5
- [x] Present three proposed company subscription plans on slide 6 with Starter at 9,900 DA per month
- [x] Show the black dashboard preview, recorded test results, three risks and editable gateway diagram on slide 7
- [x] Prepare the five-minute [[../PItch Deck/Agentic-Team-Speech.pdf|team rehearsal script]] for slides 1–7 with speaker handoffs
- [x] Revise the opening speech for slides 1–2 around Claude, Gemini and Grok working in separate departments at an Algerian distributor
- [x] Carry the same customer order through slides 3–4 and reveal Agentic with Claude, Gemini and Grok working together
- [ ] Test the proposed prices and active agent limits with distributor budget owners in Algiers
- [ ] Confirm team members, roles, interview evidence and pilot dates before submitting the pitch
- [ ] Prepare the full pitch deck with verified market, customer and business evidence

## Review before the Integration Hub · 2026-12-24

**The review covered the original checklist before the Integration Hub tasks were added.** Of the 18 MVP acceptance criteria, 4 were verified and 14 remained open. Seven open tasks belong to the deferred Agent Studio.

**What works today** — An owner can register an agent, review an exact request, approve one retry, inspect the audit trail and revoke access. The invoice demo uses simulated business tools. A successful policy decision tells you the agent had permission. It does not tell you whether the customer received an email.

| Area | Verified | Still open |
| --- | --- | --- |
| Foundations and identity · 0–1 | Local deployment, registry, teams, token rotation and revocation | Team review, customer interviews, Keycloak configuration |
| Policies and connectors · 2–3 | OPA decisions, confidential reads, scoped leases, connector implementations | Department rules within one organization, policy history, a real business-system integration |
| Approvals and audit · 4–5 | Single-use approval, owner history, on-demand signing and verification | Refund threshold, scheduled signing, automatic cost collection |
| Session rules · 6 | The same email pauses for review after an invoice read | LangGraph integration and CrewAI evaluation |
| Control Center · 7 | Owner console, activity, queue, read-only policies and audit | Provider onboarding, department management, knowledge permissions and business outcomes |
| Delivery · 8 | Local setup guide and repeatable browser checks | Broader validation, report and recorded walkthrough |

**Evidence from this review** — 108 gateway tests passed on Python 3.12 with 81.37% coverage. The run included a temporary PostgreSQL 16 database, migrations through 0010 and OPA. All 5 Rego tests passed. The Chromium checks passed on desktop and at 390px using a temporary SQLite gateway and simulated tools. See [[phases/phase-6]] and [[phases/phase-7]].

Checked tasks cover the scope stated on each line. Open tasks include partial implementations and items without evidence. The [[#MVP Acceptance Criteria (Updated for Independent Control Plane)|acceptance criteria]] track the whole product separately. The checklist also contains repeated checks and deferred work, so its totals do not measure release readiness.

## Gateway review and implementation progress

- [x] Restore gateway startup and run the Phase 0–5 regression suite
- [x] Validate OPA 0.68 policies (5 tests) and PostgreSQL migrations 0001–0010
- [x] Exercise the mock invoice-to-email flow through the gateway with PostgreSQL and OPA. See [[phases/phase-6]].
- [x] Require the registered owner for token rotation, revocation and approval decisions
- [x] Verify agent token rotation, owner review, one-use approval and audit history
- [x] Scope the agent registry, departments, knowledge, metrics and API audit export to the authenticated identity
- [x] Require an operator key to create deployment-wide tools and session rules
- [x] Carry labels from visible Company Brain items into the active session
- [x] Run 108 gateway tests on both Python 3.12 (81.37% coverage) and Python 3.14 (90.18%). Ruff passes.
- [ ] Restrict connector destinations per organization
- [x] Validate a clean Compose build and startup with Python 3.12, PostgreSQL 16 and OPA 0.68 using isolated storage and no published ports

## Phase 0 - Foundations

### Repo & infra
- [x] Set up repo, CI, Compose skeleton (docker-compose, FastAPI gateway, GitHub Actions, pytest)
- [x] Define coding standards and ADRs (CONTRIBUTING.md, adr/0001-repo-skeleton.md)
- [x] Define policy input JSON schema (contract) (gateway/schemas/policy-input.json)

### Threat model & demo
- [x] Write threat model draft (token theft, policy tampering, audit tampering, confused deputy, SSRF, tenant isolation)
- [ ] Review threat model with whole team
- [x] Fix demo scenario (finance/ops agent: read invoices, query DB, email customers, issue refunds)
- [x] Write attack script for demo (scripts/attack_demo.py)
- [ ] Schedule first 5 customer interviews

### Done when: repo runs `docker compose up` and threat model reviewed by everyone.

---

## Phase 1 - Gateway Skeleton (Control Plane Core)

### Agent registry & identity (multi-provider)
- [x] Agent registry (organizations, users, agents tables) — supports registration from any framework
- [x] Departments & teams tables (departments, teams, department_agents) — agents organized into departments
- [x] Company Brain tables (knowledge_items, knowledge_access) — shared knowledge layer with per-item access permissions (deprioritized vs. governance)
- [x] Short-lived signed tokens (JWT, agent-scoped)
- [x] Token rotation and revocation (revocation lists, agents.revoked_at)
- [ ] Configure Keycloak for OIDC. [[open-source-foundations]] lists the choice, but the gateway and Compose stack have no Keycloak configuration.

### Tool registry & invoke
- [x] Tool registry (native tools + MCP tools)
- [x] Invoke endpoint (pass-through with logging)
- [x] Mock tools for tests

### Test
- [x] Test: agent registers, calls mock tool, call recorded

### Done when: a test agent registers, calls a mock tool, call recorded.

---

## Phase 2 - Policy Engine

### OPA integration (open-policy-agent/opa)
- [x] OPA sidecar integration (docker-compose service)
- [x] Stable policy input schema (who/what/on_what/context contract)
- [x] First Rego policies (allow, deny, require_approval)
- [x] Add cross-organization rules comparing the resource tenant with the agent's organization
- [ ] Require approval between departments in the same organization. `department.rego` currently compares organization IDs.
- [x] Enforce per-item read access for confidential knowledge through agent, department and team grants
- [ ] Enforce per-item write grants for agents. The update endpoint currently requires an organization administrator.
- [x] Create the PostgreSQL policy version table and model in migration 0004
- [ ] Save and retrieve actual policy revisions when policies change
- [x] Dry-run (simulate) mode
- [x] Deny reasons in API response
- [x] Policy unit tests in CI
- [x] Review the Microsoft Agent Governance Toolkit as an alternative policy engine. See [[../adr/0002-agent-governance-toolkit-review|ADR 0002]].

### Test
- [x] Test: same call allowed/denied by policy, deny reason logged

### Done when: same call allowed or denied depending on policy, deny reason logged.

---

## Phase 3 - Connectors & Secure Execution Gateway

### Secrets store
- [x] Envelope-encrypted secrets store (Postgres + Vault-ready KEK)
- [x] HashiCorp Vault evaluation (hashicorp/vault — production secrets)

### MCP proxy/gateway (Integration Hub + Security Engine)
- [x] MCP gateway/proxy as first-class (route MCP JSON-RPC through gateway)
- [x] MCP tool discovery with policy enforcement
- [x] Record policy decisions and forwarded MCP results or errors in the gateway's audit and tool-call records
- [x] Evaluate MCPGate and fast-gateway and retain the native proxy. See [[adr/0003-phase03-tool-evaluation|ADR 0003]].
- [x] Evaluate MCP Audit Gateway as a reference for the native implementation

### Native connectors (routed through Secure Execution Gateway)
- [x] HTTP connector (allowlist, SSRF protection, no private IP ranges)
- [x] PostgreSQL connector (read-only default, parameterized queries)
- [x] SMTP email connector
- [x] Playwright MCP browser automation connector (@playwright/mcp via MCP proxy)
- [x] Company Brain ingestion pipeline (document import, ACL tagging at ingest time)
- [x] Knowledge query API with ACL enforcement applied before results returned

### Credential broker
- [x] Credential broker issues short-lived, scoped leases; agents never receive raw secrets

### Test
- [x] Test credential injection with a fake connector and exercise HTTP, PostgreSQL and SMTP with simulated transports. See `test_phase3.py` and `test_connectors.py`.
- [ ] Verify a real task through a connected business system with a brokered credential, a policy decision, an audit entry and a confirmed result

### Done when: agent does real work via MCP or native connector and never sees a password; all calls go through policy + audit.

---

## Phase 4 - Approvals

### Approval flow
- [x] Pending state
- [x] Approver queue
- [x] Approve/deny with timeout
- [x] Approval bound to exact params (hash) + full delegation chain context
- [x] Approval expiry and single-use enforcement (invalidates on param change, prevents reuse)
- [x] Share the approval gate across native and MCP requests and record the reviewer, action and exact parameters
- [x] MCP gateway approval hooks (pre-tool-call gating)
- [x] OPA approval policies (require_approval decisions)

### Emergency kill switch
- [x] Emergency kill switch (revoke tokens immediately — seconds)

### Test
- [x] Verify a refund pauses when the policy requests approval and a changed amount needs a new approval. `test_phase4.py` supplies the policy decision.
- [ ] Enforce and test the [[../planning/Demo Scenario|demo's $500 refund threshold]] using the deployed policy, including amounts below, at and above the threshold

### Done when: refund above threshold pauses until human approves; changing amount invalidates approval.

---

## Phase 5 - Audit

### Hash-chained audit
- [x] Hash-chained audit log (prev_hash, hash per row)
- [x] Sign an audit root with Ed25519 on demand and verify the signature in tests
- [ ] Schedule periodic root signing. The API and CLI currently require an explicit request.
- [x] Verify CLI (detects tampering)
- [x] Export to JSON
- [x] Optional external hash anchoring
- [x] Store and retrieve dashboard metrics, security incidents and agent costs through the gateway API
- [ ] Connect those records to the Control Center. The current overview counts tool decisions and pending approvals.

### MCP audit integration
- [x] Apply server scopes, hash-chained audit and basic PII masking in the native MCP proxy
- [ ] Verify separate role permissions for individual tools on one MCP server. The proxy checks the registered server name as the scope.

### Observability
- [x] Instrument requests with OpenTelemetry traces and counters and provide a cost-recording helper
- [ ] Connect actual agent usage to cost recording and configure log export

### Test
- [x] Test: editing a DB row detected by verification

### Done when: editing a DB row detected by verification.

---

## Phase 6 - Cross-Step Policies

### Trust labels & session-aware rules
- [x] Trust labels on data (internal, customer-supplied, web)
- [x] Carry labels through session
- [x] Session-aware rules (untrusted -> external send -> require approval)
- [ ] LangGraph integration (stateful orchestration, human-in-the-loop, durable execution)
- [ ] CrewAI evaluation (alternative multi-agent orchestration)

### Test
- [x] Verify the same mock email needs approval after an invoice read. The test uses session labels and checks the audit chain.

### Completion criterion — The gateway pauses the demo email for owner review after a read introduces customer-supplied data.

---

## Phase 7 - Console (Control Center)

### Integration Hub · Option C

**n8n account discovery** — [[phases/integration-hub|Open the setup guide]] or [try the local preview](http://127.0.0.1:3030/#demo-integrations). Choose **Connect n8n → Connect sample account** in the demo. Live owners can connect one n8n workspace each, select workflows and organize them in Agentic. This is read-only inventory. Only actions routed through the gateway receive policy checks.

**Verification** — 120 gateway tests passed on Python 3.12 with PostgreSQL 16 and OPA (81.38% coverage). Migration 0012 passed upgrade, rollback and reapplication. Chromium tested the mobile demo and a live connection to an isolated n8n 3.7.6 workspace with 106 workflows across two pages. The owner saved three to Finance, reloaded, removed one and disconnected. Regression checks covered manual setup, SDK calls, approval handling, revocation and audit.

**Decision** — Give business users guided setup and developers an SDK, REST APIs and MCP. Agents keep running in their current tools. Show which actions actually pass through Agentic. See [[architecture/modules/integration-hub]].

#### 1. Catalog and connection manager
- [x] Search and filter AI agents, business applications, custom connections and saved connections
- [x] Guide an owner through naming a connection, choosing a department and role, reviewing permissions and testing setup
- [x] Show the responsible owner, provider, last successful check, token expiry and revocation controls
- [x] Let a business user try setup safely in the demo workspace and explain recovery steps in plain language
- [ ] Offer read, write, approval and deny rules per business resource, plus daily action and financial limits
- [ ] Verify identity, gateway reachability, allowed reads, approval routing and audit events before activating governed actions

#### 2. Developer connections
- [x] Deliver a Python SDK with connection check, tool invocation and explicit approval handling
- [x] Provide a custom REST connection guide and a first authenticated check-in
- [ ] Add incoming and outgoing webhook integrations with delivery status

#### 3. MCP
- [ ] Expose Agentic as an MCP server with tool discovery, per-tool permissions, approval handling and audit
- [ ] Guide an owner through registering and testing an upstream MCP server

#### 4. n8n
- [x] Read a workflow export locally so a user can select an existing workflow without uploading its contents
- [x] Generate a credential-free n8n connection test template with step-by-step setup. Verified the downloaded file and destination in Chromium.
- [x] Run the exported test template in n8n 3.7.6 with a temporary Bearer Auth credential and confirm the gateway recorded the check-in
- [x] Connect an n8n account with a workspace address and API key, verify access and list all visible workflows without exports or code
- [x] Search by name or ID, filter by status, select individual workflows or all matching workflows and assign a department
- [x] Show saved workflows in My connections and Agents, including their n8n status
- [x] Refresh on opening the picker or on demand, match by ID, preserve previous selections on errors and flag unavailable workflows
- [x] Encrypt the saved API key, support replacing it and allow disconnecting without changing the source workflows
- [x] Add a sample account to the demo and document [[phases/integration-hub#Connect your n8n account|no-code setup]]
- [ ] Connect n8n execution events to selected workflows and display run history separately from active status
- [ ] Provide a reusable n8n node for governed actions, waiting for a decision and resuming the exact approved request
- [ ] Run an existing invoice workflow in n8n and confirm the outcome in the Control Center

#### 5. Providers and frameworks
- [ ] OpenAI function tools and MCP setup
- [ ] Claude client tools and MCP setup
- [ ] Gemini function calling
- [ ] LangGraph tool wrapper and resumable approvals
- [ ] CrewAI tool wrapper

#### 6. Business applications
- [ ] Gmail connection and approved email delivery
- [ ] Odoo invoices and customer records
- [ ] PostgreSQL guided setup and verified read-only queries
- [ ] Salesforce and other CRM connections
- [ ] Google Drive document access
- [ ] Guided configuration for internal REST APIs, ERP systems and SMTP

#### 7. Discovery, monitoring and governance
- [x] Discover and reconcile n8n workflows by ID, including duplicate names
- [ ] Extend automatic discovery and reconciliation to other supported providers
- [ ] Distinguish discovered inventory, monitored runs and governed actions using evidence for each capability
- [ ] Show connection health, last contact, failures, renewal guidance and alerts for stale connections
- [ ] Verify protected actions route through Agentic and direct business credentials are removed before labeling a connection governed
- [ ] Show provider, department, management level and confirmed task counts in a single inventory

### Backend for the Control Center
- [x] Owner-scoped agent list and activity feed with decision and agent filters
- [x] Owner review queue with exact parameters, delegation chain and approve/deny endpoints
- [x] Add 30-minute owner sessions, owner dashboard totals and audit verification. Migration 0010 and 108 gateway tests passed on Python 3.12 (81.37% coverage) and Python 3.14 (90.18%).
- [x] Invalidate outstanding approvals and record an audit event when the owner revokes an agent
- [x] Build the Next.js console and add type and production build checks to CI

### Control Center pages (Next.js + TypeScript) — PRIMARY MVP EXPERIENCE
- [x] Agents page with provider-independent registration, identity and tool scopes
- [x] Policies page with read-only session rules
- [x] Live activity page with search, decision filters and older calls
- [x] Approvals queue page with exact parameters, delegation and expiry
- [x] Audit page with a button to verify the chain
- [x] Kill switch with confirmation and a browser test that verifies token rejection
- [x] Verify the demo and owner workflows in Chromium, including a 390px phone layout. See [[phases/phase-7]].
- [x] Build both production images and test sign-in, registration, revocation, audit verification and logout through the console with PostgreSQL 16, OPA and the gateway in Compose

### Agentic Control Center (governance for IT/security teams)
- [x] Review agent identities and scoped permissions across the shared registry
- [x] Create departments and teams and assign agents to roles through the administrator API
- [ ] Manage departments, agent assignments and permissions from the Control Center
- [ ] Company Brain knowledge items + access-control lists page (deprioritized)
- [x] Approval history with exact action, parameters and reviewer (latest 100 decisions)
- [ ] Monitoring page: work completed, pending approvals, failed tasks, security incidents, agent costs

### Integration SDK (build after Control Center)
- [x] Expose HTTP APIs for registration, token issuance, tool invocation and MCP requests
- [x] Provide a Python SDK for check-in, scoped tool calls and pending approvals. See [[../sdk/python/README|Python examples]].
- [x] Document connecting n8n and registering custom Python clients in the [[phases/integration-hub|Integration Hub guide]]
- [ ] Agent onboarding guide (Gemini, Claude, OpenAI, MCP)
- [x] Document local authentication, tool invocation and the approval retry flow in [[../README|the README]]
- [ ] Publish SDK documentation with runnable provider examples

### Agent Studio (DEFERRED — post-MVP)
- [ ] Visual builder for agent instructions, model, tools, knowledge and workflow
- [ ] Department templates (Sales, Support, Finance, HR)
- [ ] SDK and APIs to create, configure and deploy agents

### Business outcome dashboards (for business owners)
- [ ] Work completed by agents
- [ ] Money saved / revenue generated where measurable
- [x] Pending approvals on the owner overview
- [ ] Failed tasks
- [ ] Security incidents
- [ ] Agent costs

### Agent Studio / visual builder (reference or adoption — DEFERRED)
- [ ] Crew AI Studio evaluation (no-code visual studio for CrewAI)
- [ ] SmythOS Studio evaluation (drag-and-drop visual agent builder)
- [ ] LangConfig evaluation (visual workflow builder for LangChain/LangGraph)
- [ ] Inkeep Agents evaluation (visual builder + TypeScript SDK, 2-way sync)

### Done when: Control Center pages functional; Integration SDK documented; business dashboard shows outcomes not just logs.

---

## Phase 8 - Red-Team & Hardening

### Security testing
- [ ] Prompt-injection test suite (automated)
- [ ] Before/after report
- [ ] Pen-test gateway against Phase 0 threat model

### Delivery
- [x] Document local installation, owner setup and testing in [[../README|the README]] and [[phases/phase-7]]
- [ ] Complete the deployment and operations guide for a customer installation
- [ ] Recorded demo

### Done when: red-team demo passes; documentation complete.

---

## Cross-Cutting Security (all phases)

- [ ] Rate limiting and per-agent budgets
- [ ] Strict input validation on every connector
- [x] Require an HTTP host allowlist, check private and reserved address ranges, and leave redirects disabled by default. See `connectors/http.py` and `test_phase3.py`.
- [x] Tenant isolation tests for sessions, activity, metrics, assignment and audit export
- [x] Knowledge ACL tests: sales agent cannot read confidential HR/finance items without grants (query, list and direct lookup)
- [ ] Department isolation tests: cross-department calls require policy approval
- [x] Pin direct gateway dependencies and record console dependency versions in `console/package-lock.json`
- [ ] Run automated dependency scans in CI
- [ ] Secrets scanning in CI
- [ ] Policy changes audited and approval-gated

---

## MVP Acceptance Criteria (Updated for Independent Control Plane)

- [ ] Agent registered from any supported framework (Gemini, Claude, OpenAI, n8n, custom, MCP) with scoped identity and full delegation chain, revoked in seconds
- [ ] Verify every business-system call has a logged decision before execution. Native and MCP paths record the decision before forwarding. External execution still needs an end-to-end check.
- [ ] Confirm agents receive no business credentials across all integrations. Envelope encryption and one-use leases are tested locally.
- [ ] Demonstrate equivalent policy enforcement for MCP and native tools. Both share the session and approval checks. Individual tools behind one MCP server still need verification.
- [x] Pause high-risk actions for owner review in the console and bind approval to the exact action, parameters and delegation context. See `policy_test.rego`, `test_phase4.py`, `test_phase6.py` and `console/tests/smoke.py`.
- [x] Record a hash chain, sign roots on demand and detect an edited row with the verification CLI. See `test_phase5.py` and `test_verify_audit.py`.
- [ ] Delegation chain provably recorded for every action (who authorized what)
- [ ] Demo prompt-injection attack blocked, report shows why with full audit trail
- [x] Run the four services locally with `docker compose up --build` (validated with isolated storage and internal networking)
- [x] Restrict confidential Company Brain reads by item. Agents without a grant cannot read private payroll or budget records. See `test_phase3.py` and `test_control_center.py`.
- [ ] Department-scoped agent registration enforced; cross-department calls require policy approval
- [ ] Business dashboard shows work completed, pending approvals, failed tasks, security incidents, and agent costs
- [ ] Multi-provider governance: single policy set applies across Gemini, Claude, OpenAI, n8n, custom agents
- [ ] Independent execution enforcement: agents cannot bypass gateway with direct credentials
- [ ] Unified observability: one audit trail for agent activity across all supported providers
- [ ] Agent assigned to a department with identity, responsibilities, and access permissions; managers administrate it from the Agentic Control Center
- [ ] Agent performs a real task in an existing business system (CRM/ERP/internal API via HTTP, database via PostgreSQL, or email via SMTP) through the gateway, never holding real credentials
- [ ] Control Center monitoring shows agent activities, completed tasks, pending approvals, failures, and security events across providers (Q5 visibility/accountability evidence)

---

## Links

- Validated by: [[phases/phase-8]]
- Required by: [[../planning/go-to-market/phases]]
- Strategic pivot: [[../planning/company/vision]]
