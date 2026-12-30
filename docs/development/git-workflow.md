# Git Workflow

## First-time setup

Clone the repository, create and activate a Python 3.11 virtual environment, then install dependencies once the dependency manifest is available.

## Daily workflow

```bash
git switch main
git pull --ff-only origin main
git switch -c feature/short-description
# implement, test, and review changes
git status
git diff --check
git add <specific-files>
git commit -m "feat: describe the change"
git push -u origin feature/short-description
```

Open a pull request from the feature branch into `main`. Review the complete diff and CI results before merging.

## Rules

- Never develop directly on `main`.
- Do not force-push shared branches.
- Prefer small, focused commits and pull requests.
- Keep secrets and local-only files out of Git.
- Delete merged feature branches when no longer needed.
