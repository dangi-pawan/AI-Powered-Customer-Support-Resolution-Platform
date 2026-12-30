# Contributing

## Branching

- Keep `main` stable.
- Use short-lived branches named by intent:
  - `feature/<scope>` for functionality
  - `fix/<scope>` for bug fixes
  - `docs/<scope>` for documentation
  - `chore/<scope>` for maintenance
- Branch from an up-to-date `main`.

## Commits

Use clear, imperative commit messages. Preferred prefixes:

- `feat:` new functionality
- `fix:` bug fix
- `docs:` documentation
- `test:` tests
- `refactor:` code restructuring
- `chore:` tooling and maintenance

Keep each commit focused.

## Pull requests

Every pull request should include:

1. Purpose and scope.
2. What changed.
3. How it was tested (include exact commands and results).
4. Documentation or configuration changes.
5. Security and data-handling implications, where relevant.

Do not merge a change with failing required checks. Review the diff before merging.

## Quality expectations

- Add tests for business rules and bug fixes.
- Keep money, permissions, dates, and approval decisions deterministic in application code.
- Validate external input at API boundaries.
- Never commit secrets, real customer data, local databases, virtual environments, or generated artifacts.
- Update documentation and `PROJECT_STATUS.md` when the project state changes.

## Local development

Use the project virtual environment and prefer `python3` commands. Exact setup and quality commands will be added alongside the application and tooling configuration.
