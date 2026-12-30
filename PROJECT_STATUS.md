# Project Status

## Project

AI-Powered Customer Support & Resolution Platform

Backend repository:
https://github.com/dangi-pawan/AI-Powered-Customer-Support-Resolution-Platform

## Current Development State

- Default branch: `main`
- Active branch: `feature/support-ticket-management`
- Python: 3.11
- Framework: FastAPI
- Database: PostgreSQL with async SQLAlchemy and Alembic infrastructure
- LLM: Ollama (integration pending)
- Architecture direction: modular monolith; see [System Architecture](docs/architecture/system-architecture.md)

## Milestones

| Stage | Scope | Status |
|---|---|---|
| 0 | Repository and engineering standards | Complete |
| 1 | Backend foundation and quality tooling | Complete |
| 2 | Database configuration and infrastructure | Complete; local migration verification pending |
| 2A | System architecture and ADR baseline | Documented |
| 3A–3C | Customer identity, authentication, and refresh sessions | Implemented; live PostgreSQL verification pending |
| 3D | Email verification and account lifecycle | Pending email delivery provider |
| 4A | Public product catalogue and administrator product management | Implemented; CI verified |
| 4B | Customer cart and order management | Merged to main; CI verified |
| 5A | Customer support ticket lifecycle and agent workflow | Implemented on feature branch; validation pending |
| 5B | SLA tracking, escalation, and assignment automation | Planned |
| 6 | Policies, deterministic resolutions, approvals, and audit | Planned |
| 7 | LLM integration and structured outputs | Planned |
| 8 | Policy RAG | Planned |
| 9 | Agents and MCP | Planned |
| 10 | Integration, observability, and deployment | Planned |

## Support ticket implementation

- Authenticated customers can create tickets, list their own tickets, read ticket details, and reply.
- Support agents and administrators can list tickets, assign active agents, update ticket status, and send public or internal messages.
- Ticket states: open, in progress, waiting for customer, resolved, and closed.
- Status changes are validated against an explicit transition map; closed tickets cannot receive new messages.
- Internal notes are excluded from customer-facing responses.
- Ticket and message data use UUID keys, foreign keys, database constraints, and query indexes.
- SLA timers, automated escalation, attachment scanning/storage, notifications, and audit event history remain future work.

## Cart and order management

- Each authenticated customer has one server-side cart; customers cannot access another customer's cart or orders.
- Customers can add, update, remove, and view cart items.
- Cart quantities are constrained to 1–99 and product availability is checked when adding items.
- Checkout validates active products and a single currency, calculates totals using Decimal, creates immutable product/SKU/name/price snapshots, and clears the cart in the same database transaction.
- Orders are customer-scoped and support listing and detail retrieval.
- Payment processing, shipping addresses, inventory reservation, tax/discount calculation, cancellation/refunds, and checkout idempotency remain future work.

## Product catalogue implementation

- Product records use UUID identifiers and unique, normalized SKU values.
- Prices use Decimal/Numeric(12, 2); negative prices are rejected by API validation and database constraint.
- Currency is stored as a three-letter uppercase code.
- Public endpoints list active products, search by name/SKU, and read active product details.
- Product creation and updates require an active administrator account and a valid access token.
- Products are deactivated rather than hard-deleted so future order history can retain references.
- Migration `20261230_0002_create_products` follows customer identity migration `20261230_0001`.

## Customer account implementation

- Customer identity and profile SQLAlchemy models.
- Argon2 password hashing and JWT access-token validation.
- Customer registration, login, and authenticated profile endpoints.
- Opaque refresh tokens stored as hashes, with rotation, reuse detection, and logout revocation.
- Refresh tokens currently travel in JSON request/response bodies; HttpOnly cookie transport and CSRF protections remain future work.
- Email verification delivery and token workflow are not implemented.

## Quality status

- Product, cart, and order API tests are included.
- Support ticket API tests are being added.
- CI status must be checked on the latest branch commit before requesting review.
- Live PostgreSQL migration and integration verification remain required.

## Engineering Rules

- Create focused feature branches from the latest agreed base.
- Keep routers thin and business rules deterministic.
- Enforce domain boundaries and database invariants.
- Never commit secrets, virtual environments, or real customer data.
- Require human approval for refund execution.
- Use idempotency for non-repeatable operations.
- Add unit, integration, API, security, and migration tests as appropriate.
- Run Ruff lint/format, mypy, and pytest before requesting review.
- Update architecture docs, ADRs, and this status file when design or milestone state changes.
- Never merge without green required checks and explicit approval.
