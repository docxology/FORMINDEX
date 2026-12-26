# Contributing to FORMINDEX

FORMINDEX works with the July 2024 FORMIS ant-literature export and is maintained as a direct-run script collection (no importable package or build backend).

## Workflow

1. Read [AGENTS.md](AGENTS.md), [docs/repository-standard.md](docs/repository-standard.md), and [docs/workflow.md](docs/workflow.md).
2. Create a focused branch from `main`. Keep `Initial_Files/` immutable and use a disposable checkout when regenerating retained outputs.
3. Keep scripts, docs, manuscript, tests, and [CHANGELOG.md](CHANGELOG.md) in sync. Never hand-edit generated bibliographies, visualizations, or reports; regenerate them from the documented scripts.
4. Run the checks in [docs/verification.md](docs/verification.md): the offline sample verifier, unit tests, version check, and manuscript validation.
5. Open a pull request with problem, change, and validation evidence. Required CI checks must pass; never commit API keys, force-push, move tags, or bypass failing gates.

Respect the third-party FORMIS fair-use terms described in [docs/workflow.md](docs/workflow.md#attribution-and-reuse); do not redistribute bulk records.
