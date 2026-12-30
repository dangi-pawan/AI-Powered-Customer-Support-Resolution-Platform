# Architecture Overview

## Product goal

Build a customer-support platform for a simulated online shop. A ticket workflow should identify the issue, protect personal information, locate relevant customer/order context, retrieve the policy valid for the relevant date and country, apply deterministic business rules, draft a response, and route actions requiring authority to a human.

## High-level components

```text
React + TypeScript UI
        |
        | HTTPS / REST
        v
FastAPI application
  |       |        |
  |       |        +--> Authentication and role checks
  |       +-----------> Ticket and approval workflows
  +-------------------> Deterministic core business rules
        |
        +--> PostgreSQL (application data and audit history)
        +--> Simulated order/payment/courier services
        +--> Policy retrieval service (later stage)
        +--> Local LLM / agent workflow (later stage)
        +--> PySpark batch analytics (later stage)
```

## Trust boundaries

- Customer messages and retrieved documents are untrusted input.
- The LLM can classify, summarise, retrieve, and draft; it cannot grant permissions or approve a refund.
- Refund eligibility and amounts are computed by deterministic Python rules.
- Authorization is checked by the backend, not by the frontend or model.
- Refund execution is simulated and requires a human approval record.
- Actions must be auditable and protected against duplicate execution.

## Implementation strategy

Build the core ticket and business-rule workflow first. Add database persistence and API access next. Introduce LLM, retrieval, agents, MCP, and analytics only after the underlying workflow is testable.

## Open decisions

Detailed technology and design choices must be captured in individual ADRs under `docs/decisions/`.
