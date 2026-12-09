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

## Day 3 – measurement history with TDD (QA-4)
- **Done:** QA-3 merged through PR #9 (all five gates green), `main` protected; QA-4 built test-first: 13 failing API/UI tests committed first (red), then the implementation (green); new endpoint `GET /api/batteries/<id>/measurements` with a JSON schema; history table on the detail page; 76 tests, REQ-011 ✅
- **Today:** QA-5 – quality KPIs from every CI run
- **Blockers:** pushes go through Deniz's machine (Claude GitHub app not installed on the repo) – works, but every merge needs a short manual step
