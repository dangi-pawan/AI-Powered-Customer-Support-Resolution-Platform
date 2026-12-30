# Architecture Decision: Customer Accounts and Commerce Data Model

- Status: Proposed for implementation
- Scope: Customer identity, product catalogue, orders, and support tickets
- Branch: feature/customer-commerce-foundation

## 1. Customer access rules

1. Anyone can browse and search the public product catalogue without an account.
2. A customer must register and authenticate before adding products to a cart or placing an order.
3. Only an authenticated customer can place an order. Every order is owned by exactly one customer account.
4. Only an authenticated customer can create a support ticket. A ticket must belong to that customer.
5. Product browsing is public; customer-specific data, carts, orders, and tickets require authentication and ownership checks.
6. Email verification is required before checkout. Registration may create an unverified account, but an unverified account cannot place an order.
7. Passwords are stored only as secure password hashes. Never store plaintext passwords or return password hashes from APIs.

## 2. Identity model

Use a shared `users` table as the authentication identity for customers and future support agents.

### users
- id: UUID primary key
- email: normalized, unique, non-null
- password_hash: non-null
- account_type: customer, agent, or admin
- is_active: boolean
- email_verified_at: nullable UTC timestamp
- last_login_at: nullable UTC timestamp
- created_at, updated_at: UTC timestamps

### customer_profiles
- id: UUID primary key
- user_id: unique foreign key to users.id
- first_name, last_name
- phone: nullable
- created_at, updated_at

A customer account is a user with account_type=customer and one customer profile. Agent-specific profile fields can be added in a separate agent profile table later. Authorization must use server-side identity and role checks, never a client-supplied customer ID as proof of ownership.

## 3. Commerce model

### products
- id: UUID primary key
- sku: unique, non-null
- name, description
- unit_price: NUMERIC/Decimal, non-negative
- currency: ISO currency code
- is_active: boolean
- created_at, updated_at

Product reads are public. Product creation and modification are restricted to authorized staff.

### orders
- id: UUID primary key
- order_number: unique, non-null
- customer_user_id: foreign key to users.id
- status: pending, confirmed, processing, shipped, delivered, cancelled
- subtotal, total_amount: NUMERIC/Decimal
- currency
- created_at, updated_at

### order_items
- id: UUID primary key
- order_id: foreign key to orders.id
- product_id: foreign key to products.id
- product_name_snapshot, sku_snapshot
- quantity: positive integer
- unit_price_snapshot: NUMERIC/Decimal
- line_total: NUMERIC/Decimal

Order item snapshots preserve what was purchased even if a product is later renamed or repriced. Order ownership is enforced in service/query logic.

## 4. Support model

### tickets
- id: UUID primary key
- ticket_number: unique, non-null
- customer_user_id: foreign key to users.id
- order_id: nullable foreign key to orders.id
- subject, description
- status: open, in_progress, waiting_on_customer, resolved, closed
- priority: low, normal, high, urgent
- assigned_agent_user_id: nullable foreign key to users.id
- created_at, updated_at, resolved_at

A ticket always belongs to an authenticated customer. An order reference is optional because a customer may raise a general question. If an order is supplied, verify that it belongs to the authenticated customer.

### ticket_messages
- id: UUID primary key
- ticket_id: foreign key to tickets.id
- sender_user_id: nullable foreign key to users.id for system-generated messages
- sender_type: customer, agent, system, ai
- body
- created_at

AI messages are drafts or clearly labelled system suggestions until an agent approves/sends them.

## 5. Additional modules (later milestones)

- Policies and policy_versions: versioned return, refund, and support rules.
- Resolution requests, approvals, and simulated refund transactions: deterministic eligibility, human approval, idempotency.
- Audit logs: actor, action, entity, timestamp, and safe metadata.
- AI conversations and response drafts: model and prompt metadata, generated draft, review status.
- Cart and cart_items: introduce before checkout implementation if cart functionality is in scope.

## 6. Key constraints and engineering rules

- UUID primary keys and timezone-aware UTC timestamps.
- Decimal/Numeric for all monetary values; never floating point.
- Unique constraints for normalized user email, SKU, order number, and ticket number.
- Foreign keys and indexes for ownership and common filters.
- Password hashing with a modern password-hashing algorithm; no plaintext or reversible password storage.
- Authenticated customer ownership checks for cart, order, and ticket access.
- Public product endpoints expose only safe catalogue fields.
- Do not trust customer IDs supplied in request bodies for ownership.
- Keep refund execution simulated and require human approval.
- Avoid hard deletes of records referenced by orders, tickets, or audit history.

## 7. Implementation order

1. Customer registration, login, email verification foundation, and customer profile.
2. Public product catalogue and staff-only product management.
3. Cart and checkout/order creation, requiring a verified customer account.
4. Customer-owned order history and order detail endpoints.
5. Ticket creation and messaging for authenticated customers.
6. Agent authentication/authorization and ticket assignment.
7. Policies, resolution, audit, and AI workflows.

Implement each stage with migrations, tests, API schemas, service/repository separation, and documentation. This document is an architecture baseline; implementation details may be refined through focused ADRs.
