# Architecture — Control Plane

The central management layer of Agentic: the independent control plane that governs agents from any provider.

## How it works, in broad terms (Q4)

Agentic works as a centralized management and control platform that connects an organization's AI agents with its departments and existing business systems.

1. Businesses register and integrate agents developed using different AI providers and frameworks, such as OpenAI, Claude, Gemini, n8n, MCP, and custom-built solutions.
2. Once connected, agents are organized into departments and assigned specific identities, responsibilities, and access permissions according to the organization's structure.
3. Through integrations with business systems such as CRM, ERP, databases, email, and internal APIs, agents interact with the tools and information required to perform their assigned tasks.
4. Managers and administrators use the **Agentic Control Center** to monitor agent activities, track completed tasks, review pending approvals, and manage permissions.
5. A security and governance layer evaluates sensitive actions, enforces organizational policies, and allows human approval when necessary (see [[execution-layer]]).

This provides businesses with a unified environment to manage their AI agents without being dependent on a single AI provider or framework.

## Components

- **Organizations** — multi-tenant isolation
- **Users** — human operators and administrators (CTO, IT, security)
- **Agents** — registered agents from any framework with scoped identities
- **Departments & Teams** — agents organized into departments; cross-department access governed by policy
- **Policies** — versioned policy rules governing agent actions across all providers
- **Integrations** — connectors to business systems, routed through the Secure Execution Gateway
- **Company Brain** — shared knowledge base; per-item access permissions (deprioritized vs. governance)
- **Billing** — subscription and usage tracking

## Design principle

Modular monolith, not microservices. Everything runs from Docker Compose, self-hostable from day one.

## Do not force

Do not force all agents to use your own runtime. Let customers bring agents built with supported frameworks and connect them through Agentic security and integration. Agentic does not own the model or framework — it governs how agents interact with the business.

## Links

- Parent: [[Index]]
- Problem: [[../Problem]]
- Execution layer: [[execution-layer]]
- Modules: [[modules]]
- Technical plan: [[../../technical/Index]]
