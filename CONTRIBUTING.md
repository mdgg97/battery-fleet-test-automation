# How we work

## From ticket to main

1. **Ticket first.** Every change starts from a GitHub issue (`QA-x`) that meets the
   [Definition of Ready](docs/process/DEFINITION_OF_DONE.md).
2. **Short-lived branch.** `feature/QA-x-short-name` (or `fix/…`, `docs/…`), created from the latest `main`.
3. **Tests with the code.** New behaviour gets tests marked with `@pytest.mark.req("REQ-xxx")`.
   New features are built test-first (red → green → refactor).
4. **Check locally.**
   ```bash
   ruff check .
   python -m pytest --cov
   ```
5. **Pull request.** Use the PR template and write `Closes #<issue>` so the issue and the board card
   close automatically on merge.
6. **Quality gates.** `lint`, `unit tests`, `api tests`, `ui tests` and `coverage` must be green.
   `main` is protected: no direct pushes, no force pushes, the branch must be up to date.
7. **Merge.** Squash merge, delete the branch. The commit message starts with the ticket ID.

## Commit messages

```
QA-3: add lint and coverage gates to CI
```

## Board

`Backlog → Ready → In progress → In review → Done`
A card moves to *In review* when its pull request is opened and to *Done* when it is merged.
