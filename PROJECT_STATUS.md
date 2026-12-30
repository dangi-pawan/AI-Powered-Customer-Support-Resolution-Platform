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

## Milestones

| Stage | Scope | Status |
|---|---|---|
| 0 | Repository and engineering standards | Complete |
| 1 | Backend foundation and quality tooling | Complete |
| 2 | Database configuration and infrastructure | Complete; local migration verification pending |
| 3A | Customer account and commerce data-model architecture | Designed |
| 3B | Customer registration, login, and profile API | Implemented; local verification pending |
| 3C | Product catalogue and order management | Planned |
| 4 | Ticket management | Planned |
| 5 | Policies, resolutions, and audit | Planned |
| 6 | LLM integration and structured outputs | Planned |
| 7 | Policy RAG | Planned |
| 8 | Agents and MCP | Planned |
| 9 | Integration and deployment | Planned |

## Customer account implementation

- Customer identity and profile SQLAlchemy models.
- Unique normalized email and customer-profile relationship.
- Argon2 password hashing through pwdlib.
- JWT access-token creation and validation.
- Customer registration, login, and authenticated profile endpoints.
- Alembic migration for users and customer_profiles.
- Email verification fields are present; email delivery and verification-token workflow are not implemented yet. Checkout must remain unavailable until verification is implemented.

## Engineering Rules

- Use feature branches and reviewed pull requests.
- Never commit secrets, virtual environments, or generated data.
- Keep business rules deterministic and independently testable.
- Require human approval for refund execution.
- Maintain auditability and idempotency.
- Update this document after each meaningful milestone.
