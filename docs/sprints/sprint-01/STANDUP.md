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

## Day 4 – quality KPIs (QA-5)
- **Done:** QA-4 merged through PR #10 (TDD, red → green, 76 tests); KPI definitions in `docs/process/KPIS.md` (quality, delivery and product KPIs with formula, target and source); `tools/kpi_report.py` calculates pass rate, requirement coverage, line coverage, flaky tests (two runs of the same commit) and duration on every CI run and fails the build when pass rate or requirement coverage drop below 100 %; the KPI tool has its own unit tests (86 tests in total)
- **Today:** QA-6 – AI agent for CI failure triage
- **Blockers:** none

## Day 5 – AI failure triage agent (QA-6)
- **Done:** QA-5 merged through PR #11; triage agent in `agents/`: rules extract hard evidence (exception, file:line, rerun result), a local LLM via Ollama gives a second opinion in JSON, a guardrail rejects invalid answers, hard evidence beats the model, disagreements are flagged for human review; bug report drafts instead of automatic filing; runs automatically in CI when a test job fails; built and tested on JUnit reports from four intentionally broken builds (all classified correctly); 107 tests
- **Today:** QA-6 evaluation – labelled set of failures, accuracy of rules vs. local model
- **Blockers:** none (decision: Ollama as the local model, no API key needed)

## Day 6 – evaluation of the triage agent (QA-6)
- **Done:** QA-6 agent merged through PR #12; labelled evaluation set of 18 real failures from intentionally broken builds (7 product bugs, 7 test bugs, 2 environment, 2 flaky); `agents/evaluate.py` compares rules, LLM and agent and counts silent errors; rules v1 83.3 % → v2 94.4 % after fixing two gaps the evaluation exposed (schema violations; typo imports vs. missing dependencies); one known limit documented (wrong expected value in a test); the evaluation also found a bug in our own traceability plugin (unknown requirement IDs aborted the session invisibly) – fixed; regression guard in the unit tests; local LLM run (llama3.1, CPU, ~43 s per failure): model alone 83.3 %, and letting it overrule the rules dropped the agent to 83.3 % → decision policy v2 (rules decide, LLM reviews) brings it back to 94.4 % on the same recorded answers; 116 tests
- **Today:** run the evaluation with the local model (Ollama) and compare; then sprint review, retro and release v0.1.0 (QA-8)
- **Blockers:** none

## Day 7 – sprint review, retrospective, release (QA-8)
- **Done:** QA-6 evaluation merged through PR #13; sprint review (goal reached, 30/30 committed points, KPIs, defects found, burndown, demo script), retrospective with actions for Sprint 2, `CHANGELOG.md`, release `v0.1.0`
- **Next:** Sprint 2 planning
- **Blockers:** none
