# ADR 0002: Browser authentication and CSRF protection

- **Status:** Proposed; implementation pending
- **Date:** 2026-12-30

## Context

The current customer API issues a JWT in a JSON response and authenticates requests with an Authorization bearer header. The target client is a browser-based application where HttpOnly cookies reduce exposure of credentials to JavaScript, but cookie authentication introduces CSRF considerations.

## Decision

Adopt a server-managed refresh-session design:
- Short-lived access JWT in a narrowly scoped HttpOnly cookie.
- High-entropy opaque refresh token in a narrowly scoped HttpOnly cookie.
- Persist only a cryptographic hash of refresh tokens with user, session/family, expiry, revocation, and rotation metadata.
- Rotate refresh tokens atomically on refresh. Detect reuse of a previously rotated token and revoke the affected token family.
- CSRF token is separate from the credential cookies and is sent in a custom header on state-changing requests. Validate the token using a session-bound or signed double-submit design and validate Origin/Referer against an explicit allow-list.
- Logout revokes the server-side refresh session and clears cookies.
- Set Secure in production, HttpOnly on credentials, explicit SameSite, and narrow Path/Domain attributes.

## Security constraints

- Never store raw refresh tokens.
- Never accept refresh tokens in URLs.
- Do not rely on SameSite alone for CSRF protection.
- Do not use wildcard credentialed CORS.
- Apply rate limits to authentication endpoints.
- Access JWTs must validate algorithm, expiry, token purpose, issuer, and audience where configured.
- Refresh rotation and reuse detection must be transaction-safe under concurrent requests.

## Deployment questions to resolve before implementation

- Frontend/API origin topology (same-site or cross-site).
- Allowed frontend origins.
- Whether multiple devices/sessions are supported.
- Session idle and absolute lifetime requirements.
- Cookie names, paths, SameSite policy, and domain based on deployment hostnames.

## Acceptance criteria

- Login sets access, refresh, and CSRF cookies with expected attributes.
- Refresh rotates refresh token atomically and invalidates the old token.
- Reuse of a rotated refresh token revokes its family.
- Unsafe requests fail without valid CSRF header/token and trusted origin.
- Safe methods do not require CSRF header.
- Logout revokes the session and clears cookies.
- Tests cover expired, revoked, malformed, replayed, and concurrently reused refresh tokens.
- No auth secret or token is exposed in JSON responses, logs, URLs, or exception messages.
