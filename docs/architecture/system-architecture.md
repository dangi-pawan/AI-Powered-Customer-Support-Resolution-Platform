# System Architecture

**Status:** Proposed baseline; implementation is incremental.  
**Last reviewed:** 2026-12-30

## 1. Purpose and scope

The platform provides customer support and resolution workflows for an online shop. It accepts customer requests, protects sensitive data, retrieves applicable policy versions, evaluates deterministic business rules, prepares AI-assisted response drafts, and routes sensitive actions to authorized human approvers.

The initial deployment is a **modular monolith**. Domain modules live in one FastAPI application and one PostgreSQL database. This keeps operational complexity low while preserving boundaries that can be extracted later if evidence justifies it.

## 2. Architecture principles

1. Domain rules are deterministic, explicit, versioned, and testable.
2. The API layer validates transport input and delegates use cases; it does not own business decisions.
3. Database constraints protect invariants even when application code has defects.
4. External calls are isolated behind adapters with timeouts, bounded retries, and observable failures.
5. Every sensitive state transition is authorized and auditable.
6. LLM output is untrusted. It cannot authorize refunds, change order state, or bypass policy.
7. Customer data is minimized, access-controlled, and redacted before AI processing.
8. Use asynchronous I/O for network/database work; do not block the event loop.
9. Prefer simple, operable infrastructure. Introduce queues, vector search, and distributed services only when required.
10. Document design decisions and verify them with tests and CI.

## 3. Context and high-level components

```mermaid
flowchart TB
    C[Customer Web / Mobile Client] -->|HTTPS| API[FastAPI Application]
    Agent[Support Agent Console] -->|HTTPS| API
    API --> Auth[Identity / Authorization]
    API --> Domains[Domain Modules]
    Domains --> PG[(PostgreSQL)]
    Domains --> Cache[(Redis - when introduced)]
    Domains --> Adapters[Integration Adapters]
    Adapters --> Shop[Order / Payment / Courier Systems]
    Domains --> Jobs[Background Jobs - when introduced]
    Jobs --> AI[AI Orchestration]
    AI --> Model[Ollama / Approved Model Provider]
    AI --> Retrieval[Policy Retrieval]
    Retrieval --> PG
    API --> Obs[Logs / Metrics / Traces]
    Domains --> Obs
    Jobs --> Obs
```

### Component responsibilities

| Component | Responsibility | State |
|---|---|---|
| FastAPI API | HTTP routing, request validation, response contracts | Implemented foundation |
| Identity | Registration, authentication, sessions, authorization | Basic customer auth implemented; secure cookie/session work pending |
| Customer | Customer identity and profile | Initial implementation present |
| Commerce | Products, orders, payments, refunds | Planned |
| Support | Tickets, messages, assignment, SLA | Initial ticket lifecycle implemented; SLA automation pending |
| Policy | Versioned policy publication and retrieval | Planned |
| Resolution | Deterministic eligibility and resolution workflow | Planned |
| AI orchestration | Classification, retrieval assistance, response drafting | Planned |
| Integration adapters | Payment/order/courier boundaries and simulated providers | Planned |
| Background jobs | Async work, retries, scheduled SLA processing | Planned |
| Observability | Structured logs, metrics, traces, audit events | Foundation/planned by capability |

## 4. Deployment shape

### Initial deployment

- One stateless FastAPI application process (multiple workers in production).
- PostgreSQL as the source of truth.
- Redis only for clearly defined ephemeral or coordination use cases when introduced.
- Local Ollama for development; model access is isolated behind an interface.
- Reverse proxy / ingress terminates TLS and forwards trusted headers.
- Secrets supplied through environment/secret manager, never committed.

### Evolution path

Start with a modular monolith. Extract a worker or service only when independent scaling, fault isolation, team ownership, or deployment cadence provides measurable benefit. Do not start with microservices.

## 5. Backend code organization

Target structure (not all modules exist yet):

```text
app/
  main.py
  api/                 # API-level wiring, middleware, exception handlers
  core/                # settings, security primitives, logging
  db/                  # engine, session, base, migration integration
  common/              # shared primitives; avoid dumping domain logic here
  features/
    customers/
      router.py
      schemas.py
      models.py
      service.py
      repository.py    # add when query complexity justifies it
      dependencies.py
    commerce/
    support/
    policies/
    resolutions/
    audit/
  integrations/        # external provider interfaces and adapters
  workers/             # background task entry points
tests/
  unit/
  integration/
  api/
  security/
docs/
  architecture/
  adr/
  runbooks/
```

Rules:
- A feature owns its domain models, schemas, use cases, and persistence access.
- Routers are thin: parse/validate, call a use case, map expected errors.
- Do not create generic repository abstractions without a concrete need.
- Do not import one feature's internal implementation from another; expose a deliberate service/interface.
- Avoid circular dependencies and global mutable request state.

## 6. Core request and resolution flows

### Customer support request

1. Client sends a request over HTTPS.
2. API authenticates the session and authorizes the requested resource.
3. Input is validated, rate-limited, and assigned an idempotency key where the operation can be retried.
4. PII is identified and redacted before any model call.
5. Ticket and message are persisted with transactionally consistent state.
6. Applicable policy version and order context are retrieved through authorized domain interfaces.
7. Deterministic rules calculate available actions and eligibility.
8. AI may classify the request or draft a response using only permitted context.
9. Output is schema-validated and checked against policy constraints.
10. A human reviews sensitive or uncertain outcomes.
11. State changes and audit events are committed; customer response is delivered.
12. Metrics and traces capture latency, errors, and outcome without logging secrets or unnecessary PII.

### Refund safety flow

- Eligibility and amount are computed by deterministic application code from trusted order/payment data and a specific policy version.
- AI can summarize evidence or draft an explanation; it cannot approve or execute a refund.
- Refund execution requires an authorized human approval, an idempotency key, and a durable audit record.
- Payment integration is simulated in this project until a separately reviewed provider integration exists.
- Repeated requests must not create duplicate refunds.

## 7. Data architecture

PostgreSQL is the authoritative transactional store.

Expected domain areas:
- Identity: users, customer profiles, sessions/refresh-token families, roles/permissions.
- Commerce: products, orders, order items, payments, refunds.
- Support: tickets, messages, assignments, status history, SLA events.
- Policy: policy documents, immutable versions, publication metadata.
- Resolution: eligibility evaluations, approvals, execution attempts.
- Audit: append-oriented security and business audit events.

Data rules:
- Use UUID primary keys where appropriate and timezone-aware timestamps stored in UTC.
- Enforce uniqueness, foreign keys, check constraints, and useful indexes in migrations.
- Normalize email before persistence and enforce uniqueness in the database.
- Store monetary values as integer minor units plus ISO currency code (or fixed-precision numeric with an explicit currency); never use binary floats.
- Keep policy version identifiers with decisions so results can be reproduced.
- Use transactions for state transitions; use optimistic concurrency/version columns where concurrent updates could conflict.
- Do not store raw refresh tokens. Store cryptographic hashes and metadata.
- Avoid soft deletion by default; define retention and deletion requirements per domain.

## 8. Authentication and browser security

Target browser model:
- Access JWT in an HttpOnly cookie with short lifetime.
- Opaque refresh token in an HttpOnly cookie, rotated on every successful refresh.
- Store only a hash of the refresh token in PostgreSQL, with expiry, revocation, family/session metadata, and reuse detection.
- CSRF protection for state-changing cookie-authenticated requests: a separate readable CSRF cookie and matching request header, validated server-side. Use strict Origin/Referer validation as defense in depth.
- Cookies use Secure in production, HttpOnly for credentials, Path/Domain scoped narrowly, and an explicit SameSite policy compatible with the deployment topology.
- Logout revokes the server-side refresh session and clears cookies.
- Access token validation checks signature, algorithm allow-list, expiry, issuer/audience where configured, and token purpose.
- Authorization is enforced server-side for every resource and action; authentication alone is not authorization.
- Apply rate limits to login, registration, refresh, and sensitive endpoints.
- Do not put credentials or sensitive personal data in URLs or logs.

CSRF note: SameSite is defense-in-depth, not a replacement for CSRF tokens and origin validation. A double-submit design must bind the submitted token to the authenticated session or use a signed token to prevent cookie injection.

## 9. AI and retrieval safety

- Treat customer content, files, retrieved policies, and model output as untrusted.
- Separate system instructions from retrieved/customer content.
- Use allow-listed tools with narrow schemas and least privilege.
- Model tools cannot directly write payment/refund state.
- Validate structured outputs with Pydantic and reject invalid or unsupported claims.
- Ground policy statements in the exact policy version retrieved.
- Redact PII before model calls and avoid sending secrets or payment credentials.
- Add prompt-injection tests, tool authorization tests, and evaluation datasets before enabling customer-facing automation.
- Keep human review for refunds, account security, legal/safety cases, and low-confidence outcomes.

## 10. Reliability and operational controls

- Set explicit connect/read/write timeouts for external dependencies.
- Retry only transient, idempotent operations with bounded exponential backoff and jitter.
- Use idempotency keys for payment/refund and other non-repeatable operations.
- Use an outbox pattern if database state and asynchronous event publication must be atomic.
- Do not hold database transactions open during model or external network calls.
- Add health endpoints for liveness and readiness; readiness checks required dependencies.
- Emit structured logs with correlation/request IDs. Never log passwords, tokens, cookies, authorization headers, or raw sensitive content.
- Add metrics for request latency/error rates, database pool pressure, queue lag, model latency, policy retrieval quality, and resolution outcomes.
- Define backup, restore, migration, and incident runbooks before production launch.

## 11. Quality strategy

Required gates for a feature:
1. Unit tests for domain rules and security primitives.
2. Integration tests against PostgreSQL for persistence, constraints, and transaction behavior.
3. API tests for request/response contracts, authorization, and failure paths.
4. Security tests for CSRF, refresh rotation/reuse, cookie flags, access control, and rate limits.
5. Migration upgrade/downgrade verification on a disposable database.
6. Ruff lint and format checks, mypy, and complete pytest suite.
7. Documentation and PROJECT_STATUS update.

A green CI run is necessary but not sufficient: review data migration safety, security behavior, and operational impact.

## 12. Environments and release

- Development, testing, staging, and production must use separate databases and credentials.
- Tests must never target a developer or production database.
- Migrations are reviewed artifacts; do not use create_all in production.
- Deploy immutable builds; run migrations as a controlled release step.
- Rollback strategy must account for data migrations (prefer expand/contract for breaking schema changes).
- Production secrets are injected by a secret manager and rotated through a documented process.

## 13. Known gaps at this baseline

- Existing customer login returns an access token in JSON and uses bearer authentication; it is not yet the target cookie-based session design.
- Refresh-token persistence, rotation, reuse detection, CSRF, logout, and cookie policy are not implemented.
- Email verification delivery and token workflow are not implemented.
- Role/permission administration and authorization policy are not complete.
- Ticket SLA automation, policy, resolution, audit, workers, and AI modules remain future milestones.
- Redis, queue, metrics, tracing, and deployment topology are not yet implemented.
- Existing CI currently has a Ruff failure; the last inspected run had 11 passing tests and 14 lint findings. Formatting and type checking were skipped in that run.

## 14. Architecture governance

Any material cross-cutting change must include:
- Context and problem statement.
- Options considered and trade-offs.
- Chosen design and consequences.
- Security, privacy, data, operational, and migration impacts.
- Tests and acceptance criteria.

Record durable decisions in `docs/adr/`. Revisit decisions when requirements or evidence change; do not silently change architecture through incidental code edits.
