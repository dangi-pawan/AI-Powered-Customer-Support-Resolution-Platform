# AI-Powered Customer Support & Resolution Platform

A customer support and resolution platform for an online shop. The system receives support tickets, protects personal information, retrieves applicable policies, applies deterministic business rules, drafts responses, and routes sensitive actions such as refunds to human approvers.

> **Safety boundary:** This project uses synthetic data and simulated payment/refund services. The language model may assist with classification, retrieval, and drafting; it must not independently authorize refunds or bypass application rules.

## Project status

See [PROJECT_STATUS.md](PROJECT_STATUS.md) for implementation state, decisions, and next steps.

## Architecture

The initial design is a **modular monolith** with explicit domain boundaries, PostgreSQL as the transactional source of truth, and AI isolated behind controlled orchestration interfaces. See [System Architecture](docs/architecture/system-architecture.md) and [Architecture Decision Records](docs/adr/).

- **Backend:** Python 3.11+, FastAPI, Pydantic
- **Persistence:** PostgreSQL, SQLAlchemy, Alembic
- **Frontend:** React + TypeScript (separate repository)
- **AI runtime:** Local Ollama during development, behind a model adapter
- **Retrieval:** Versioned policy retrieval; embeddings/vector search added when justified
- **Workflow:** Background jobs, then LangGraph/MCP where they provide concrete value
- **Analytics:** PySpark batch jobs
- **Quality:** pytest, Ruff, mypy, security tests, migration tests, and GitHub Actions

Technology choices and material trade-offs are recorded in ADRs. Planned components are not represented as implemented.

## Repository layout

| Path | Responsibility |
|---|---|
| `app/` | FastAPI application, feature modules, models, and schemas |
| `app/core/` | Configuration and security primitives |
| `app/db/` | Database engine, sessions, and metadata |
| `app/features/` | Domain-owned API and application modules |
| `integrations/` | External provider adapters (target structure) |
| `workers/` | Background job entry points (target structure) |
| `data/policies/` | Versioned policy source files |
| `eval/` | Evaluation datasets, scripts, and results |
| `docs/architecture/` | System architecture and operational design |
| `docs/adr/` | Architecture Decision Records |

## Development setup

The detailed local setup will be documented as dependencies and services are added. Do not commit virtual environments, secrets, real customer data, or generated datasets.

## Engineering workflow

1. Define the problem, acceptance criteria, and security/data impact.
2. Create a focused feature branch from the latest agreed base.
3. Record material design decisions in an ADR.
4. Implement the smallest complete change with tests and documentation.
5. Run pytest, Ruff lint/format, mypy, and relevant migration/security checks.
6. Open a pull request and review it before merging.
7. Update `PROJECT_STATUS.md` when a meaningful milestone changes.

## Security principles

- Treat customer messages, uploaded content, and retrieved policy text as untrusted data.
- Enforce authorization and business limits in application code.
- Keep refund calculation deterministic and auditable.
- Require human approval before a simulated refund is executed.
- Use idempotency controls to prevent duplicate refund execution.
- Route legal, medical, safety, and other sensitive cases to a human.

## License

License to be decided.
