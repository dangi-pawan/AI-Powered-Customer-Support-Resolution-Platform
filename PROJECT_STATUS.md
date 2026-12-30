# Project Status

## Project

AI-Powered Customer Support & Resolution Platform

Backend repository:
https://github.com/dangi-pawan/AI-Powered-Customer-Support-Resolution-Platform

## Current Development State

- Default branch: `main`
- Active branch: `feature/customer-commerce-foundation`
- Python: 3.11
- Framework: FastAPI
- Database: PostgreSQL with async SQLAlchemy and Alembic infrastructure
- LLM: Ollama (integration pending)
- Architecture direction: modular monolith; see [System Architecture](docs/architecture/system-architecture.md)

## Architecture baseline

- High-level component boundaries and request flows documented.
- PostgreSQL designated as transactional source of truth.
- AI constrained to assistance; deterministic rules and human approval own sensitive decisions.
- Security target documents cookie sessions, refresh rotation, CSRF, and server-side authorization.
- Architecture decisions recorded in ADRs.
- Architecture is a target design; planned components are not claimed as implemented.

## Milestones

| Stage | Scope | Status |
|---|---|---|
| 0 | Repository and engineering standards | Complete |
| 1 | Backend foundation and quality tooling | Complete |
| 2 | Database configuration and infrastructure | Complete; local migration verification pending |
| 2A | System architecture and ADR baseline | Documented; implementation alignment ongoing |
| 3A | Customer account and commerce data-model architecture | Designed |
| 3B | Customer registration, login, and profile API | Implemented; local verification pending |
| 3C | Secure cookie sessions, refresh rotation, CSRF, logout | Planned; replaces current bearer-token transport |
| 3D | Email verification and account lifecycle | Planned |
| 4 | Product catalogue and order management | Planned |
| 5 | Ticket management | Planned |
| 6 | Policies, deterministic resolutions, approvals, and audit | Planned |
| 7 | LLM integration and structured outputs | Planned |
| 8 | Policy RAG | Planned |
| 9 | Agents and MCP | Planned |
| 10 | Integration, observability, and deployment | Planned |

## Customer account implementation

- Customer identity and profile SQLAlchemy models.
- Unique normalized email and customer-profile relationship.
- Argon2 password hashing through pwdlib.
- JWT access-token creation and validation.
- Customer registration, login, and authenticated profile endpoints.
- Alembic migration for users and customer_profiles.
- Email verification fields are present; email delivery and verification-token workflow are not implemented.
- Current authentication returns an access token in JSON and uses bearer authentication. It does not yet implement refresh tokens, cookie transport, CSRF, or logout.

## Quality status

The latest inspected CI run (run 52730343927) completed with:
- Tests: 11 passed.
- Ruff: failed with 14 lint findings.
- Formatting and mypy: skipped because the lint step failed.

Do not treat the branch as CI-green until a new run passes every required job.

## Engineering Rules

- Create focused feature branches from the latest agreed base.
- Define acceptance criteria and design impact before implementation.
- Keep routers thin and business rules deterministic.
- Enforce domain boundaries and database invariants.
- Never commit secrets, virtual environments, or real customer data.
- Require human approval for refund execution.
- Use idempotency for non-repeatable operations.
- Add unit, integration, API, security, and migration tests as appropriate.
- Run Ruff, formatting, mypy, and pytest before requesting review.
- Update architecture docs, ADRs, and this status file when design or milestone state changes.
- Never merge without green required checks and explicit approval.
