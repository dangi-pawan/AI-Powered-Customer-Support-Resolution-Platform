# ADR 0001: Build the platform incrementally

- **Status:** Accepted
- **Date:** 2026-12-30

## Context

The project spans API development, deterministic business logic, analytics, retrieval, LLMs, agents, and deployment. Implementing all layers at once would make correctness and debugging difficult.

## Decision

Build one working vertical slice at a time. Start with deterministic business rules and a small API foundation, then add persistence, analytics, LLM integration, retrieval, and agent orchestration in later stages. Every stage must remain runnable and testable.

## Consequences

- Core business rules can be tested without an LLM.
- AI capabilities are added behind explicit application boundaries.
- Each stage has a smaller reviewable change.
- Some advanced components will remain intentionally absent until their prerequisites are complete.
