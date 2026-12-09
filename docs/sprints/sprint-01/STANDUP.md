# Sprint 1 – Daily stand-up

## Day 0 – before the sprint
- **Done:** test framework (62 tests: unit, API, UI), traceability matrix, CI pipeline, product brief
- **Today:** push to GitHub, sprint planning
- **Blockers:** none

## Day 1 – sprint planning
- **Done:** CI actions updated to Node 24 versions (no more deprecation warnings); user stories US-01 … US-08 with Gherkin acceptance criteria (`features/`); REQ-011 added for the new history feature; issues QA-1 … QA-8 and the project board created with a `gh` script
- **Today:** QA-1 and QA-2 → Done; prepare QA-3 (quality gates)
- **Blockers:** none

## Day 2 – quality gates (QA-3)
- **Done:** board set up, QA-1 and QA-2 closed; CI now has a lint gate (Ruff), a coverage gate (≥ 90 %, currently ~98 %) and protected `main`; the coverage report found an untested redirect → test added (63 tests)
- **Today:** first change delivered through the full flow: branch → pull request → green checks → squash merge
- **Blockers:** none
