# ADR 0001: Modular monolith and domain boundaries

- **Status:** Accepted as the initial architecture direction
- **Date:** 2026-12-30
- **Decision owners:** Project engineering

## Context

The project needs production-oriented domain separation without the operational overhead of distributed services during early development. The initial capabilities are customer identity, commerce, support tickets, policy evaluation, and AI-assisted resolution.

## Decision

Build a modular monolith using FastAPI, PostgreSQL, async SQLAlchemy, and Alembic. Each business capability owns its models, schemas, use cases, and persistence access. Cross-domain calls go through explicit interfaces/use cases. Keep one deployable application initially.

Use PostgreSQL as the transactional source of truth. Add Redis, background workers, vector retrieval, and separate services only when a concrete requirement and operational design justify them.

## Consequences

### Benefits
- One deployment and transaction boundary for early domain workflows.
- Lower operational and debugging complexity.
- Domain boundaries make future extraction possible.
- Strong relational constraints and transactions for money-related workflows.

### Costs and constraints
- Module boundaries must be enforced through code review and tests.
- A shared database requires disciplined ownership of tables and migrations.
- Scaling domains independently is not available until extraction is justified.

## Guardrails

- No direct cross-feature table mutation without an explicit domain contract.
- No business logic in routers.
- No network calls while holding database transactions.
- Sensitive state transitions must be authorized, idempotent, and audited.
- AI output cannot authorize financial actions.
