# Architecture — Departments & Teams

Agents are organized into departments and teams, not treated as isolated chatbots. Each department has a manager agent that coordinates the work, plus specialist agents (e.g. Lead Research, CRM, Sales, Reporting).

This implements the department-based organization from Q4/Q6: once connected, agents are organized into departments (e.g. sales, human resources, finance, accounting, customer service, operations) and assigned specific identities, responsibilities, and access permissions according to the organization's structure.

## Components

- **departments** — department records (name, owner organization, manager agent)
- **teams** — team records within a department
- **department_agents** — agents assigned to a department/team with scoped identity, responsibilities, and access permissions
- **Agentic Security Layer** — Identity · Permissions · Approval · Audit · Monitoring wrapping every department (company-wide access management, enforced centrally rather than per framework)
- **Department-scoped policy** — cross-department agent calls require explicit policy approval

## Design principle

The LLM only proposes actions; the gateway decides. Department boundaries are enforced by policy, not by agent prompts.

## Links

- Parent: [[modules]]
- Strategy: [[../../../../planning/product/capabilities]]
- Problem: [[../../../../planning/Problem]]
- Data model: [[../../data-model]]
