# AI-Powered Customer Support & Resolution Platform

A learning and engineering project for an online-shop customer support platform. The system receives support tickets, protects personal information, retrieves applicable policies, applies deterministic business rules, drafts responses, and routes sensitive actions such as refunds to human approvers.

> **Safety boundary:** This project uses synthetic data and simulated payment/refund services. The language model may assist with classification, retrieval, and drafting; it must not independently authorize refunds or bypass application rules.

## Project status

See [PROJECT_STATUS.md](PROJECT_STATUS.md) for the current implementation stage, decisions, and next steps.

## Planned architecture

- **Backend:** Python 3.11+, FastAPI, Pydantic
- **Persistence:** PostgreSQL, SQLAlchemy, Alembic
- **Frontend:** React + TypeScript (separate repository)
- **AI runtime:** Local Ollama during development
- **Retrieval:** Policy search, embeddings, and vector search (introduced in a later stage)
- **Workflow:** LangGraph and MCP (introduced after core business workflows)
- **Analytics:** PySpark batch jobs
- **Quality:** pytest, linting, type checking, and GitHub Actions

Technology choices will be introduced incrementally and recorded in Architecture Decision Records (ADRs).

## Repository layout

| Path | Responsibility |
|---|---|
| `app/` | FastAPI application, API routes, models, and schemas |
| `core/` | Configuration and deterministic business rules |
| `services/` | Simulated order, payment, and courier integrations |
| `search/` | Policy indexing and retrieval |
| `agents/` | AI-assisted workflow orchestration |
| `mcp_server/` | Controlled tools exposed through MCP |
| `spark_jobs/` | Batch analytics |
| `data/policies/` | Versioned policy source files |
| `eval/` | Evaluation datasets, scripts, and results |
| `docs/` | Architecture, decisions, development, and operations documentation |

## Development setup

The detailed local setup will be documented as dependencies and services are added. Do not commit virtual environments, secrets, real customer data, or generated datasets.

## Engineering workflow

1. Create a focused issue or task with acceptance criteria.
2. Create a feature branch from the latest `main`.
3. Implement the smallest complete change with tests and documentation.
4. Run the relevant checks locally.
5. Open a pull request and review it before merging.
6. Update `PROJECT_STATUS.md` when a meaningful milestone changes.

## Security principles

- Treat customer messages, uploaded content, and retrieved policy text as untrusted data.
- Enforce authorization and business limits in application code.
- Keep refund calculation deterministic and auditable.
- Require human approval before a simulated refund is executed.
- Use idempotency controls to prevent duplicate refund execution.
- Route legal, medical, safety, and other sensitive cases to a human.

## License

License to be decided.
