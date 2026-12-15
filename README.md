# Battery Fleet – Test Automation Framework

![tests](https://github.com/mdgg97/battery-fleet-test-automation/actions/workflows/tests.yml/badge.svg)

A test automation framework in **Python + pytest + Playwright** for a small
battery monitoring web application (*Battery Fleet Monitor*). The app shows the
**State of Health (SoH)** of a battery fleet and lets engineers record new
capacity measurements, through a web UI and a REST API.

The goal of this repository is to show how I build a maintainable test suite
end to end: test design, API and UI automation, traceability and CI.

**Product context:** [Product brief](docs/product/PRODUCT_BRIEF.md) · [User stories](docs/product/USER_STORIES.md) · [Acceptance criteria (Gherkin)](features/) ·
**Plan:** [Roadmap](ROADMAP.md) · [Sprint 1](docs/sprints/sprint-01/SPRINT_PLAN.md) ([review](docs/sprints/sprint-01/REVIEW.md), [retro](docs/sprints/sprint-01/RETRO.md)) · [Changelog](CHANGELOG.md) ·
[Definition of Done](docs/process/DEFINITION_OF_DONE.md)

## What it demonstrates

| Area | How |
|---|---|
| **Test design (ISTQB)** | Equivalence partitioning and boundary value analysis around the 70 % / 80 % SoH thresholds and the 120 % plausibility limit |
| **API testing** | Functional, negative, authentication/authorization (401/403/404/422) and **contract tests** with JSON Schema |
| **UI / E2E testing** | Playwright with the **Page Object Model**, `data-testid` locators, auto-waiting assertions (no `sleep`) |
| **Test isolation** | Each test starts from the same seed data via a reset hook; a fresh browser context per test |
| **Debuggability** | On failure: full-page screenshot + Playwright trace (`npx playwright show-trace ...`) |
| **Traceability** | `@pytest.mark.req("REQ-xxx")` links tests to [requirements](docs/requirements.json); a matrix is generated after every run |
| **Quality KPIs** | Pass rate, requirement coverage, line coverage, flaky tests and duration calculated on every run ([definitions](docs/process/KPIS.md)) |
| **AI agent** | [CI failure triage](docs/agents/TRIAGE_AGENT.md): classifies failed tests (product bug / test bug / flaky / environment) and drafts bug reports; local LLM via Ollama, rules verify the model, human in the loop |
| **CI/CD** | GitHub Actions: lint gate, unit/API/UI suites in parallel, coverage gate (≥ 90 %), protected `main` |

## Built test-first: measurement history (QA-4)

The history feature was developed with TDD; the two commits of its pull request show it:
1. `QA-4: add failing acceptance tests … (red)` – 13 new API/UI tests, all failing
2. `QA-4: implement measurement history (green)` – minimal implementation, 76/76 passing

The acceptance criteria live in [`features/measurement_history.feature`](features/measurement_history.feature),
the API contract in [`tests/schemas/measurement.json`](tests/schemas/measurement.json).

## AI failure triage (QA-6)

When a test job fails, an agent classifies every failure and writes bug report drafts for a human
to review. It was built on JUnit reports from real, intentionally broken builds – a changed
threshold (product bug), a typo in a test, a wrong locator, an unreachable server.
Design: [docs/agents/TRIAGE_AGENT.md](docs/agents/TRIAGE_AGENT.md).

**Evaluated, not just demoed:** on 18 labelled failures from intentionally broken builds the
rules reach 94.4 % accuracy (83.3 % before the evaluation exposed two rule gaps), with one
known limit documented. With a local LLM (llama3.1 via Ollama) the measurement showed that letting
the model overrule the rules **lowered** accuracy to 83.3 % – so the model's role was changed to
reviewer, back to 94.4 %. The evaluation also found a bug in the project's own test tooling.
Results and method: [docs/agents/EVALUATION.md](docs/agents/EVALUATION.md).

## A real bug found by the tests

The boundary value test `test_soh_calculation[3.6-3.0-120.0]` failed on the first run:
a 3.6 Ah measurement on a 3.0 Ah cell is exactly 120 % and must be accepted, but the
code compared `3.6 > 3.0 * 1.2` and in floating point `3.0 * 1.2 == 3.5999999999999996`.
The fix compares the rounded ratio instead ([app/domain.py](app/domain.py)).
This is exactly why boundaries are tested **on** the limit, not only around it.

## Project structure

```
app/                      system under test (Flask web UI + REST API)
docs/requirements.json    requirements REQ-001 ... REQ-011
docs/product/             product brief, user stories
docs/sprints/             sprint plan, stand-ups, review, retro
features/                 acceptance criteria in Gherkin, tagged with requirement IDs
scripts/sprint-01/        sets up labels, issues and the project board with the GitHub CLI
tests/
  conftest.py             live server, API client, browser, traceability plugin
  unit/                   domain logic – boundary values
  api/                    REST API – functional, contract, security, negative
  schemas/                JSON Schema used for contract tests
  ui/pages/               Page Objects (LoginPage, DashboardPage, BatteryDetailPage)
  ui/                     end-to-end browser tests
  data/triage/            JUnit reports of intentionally broken builds (agent test data)
agents/                   AI agents (LLM client: offline mock or local Ollama)
tools/                    KPI report
.github/workflows/        CI pipeline
```

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
python -m playwright install chromium

python -m pytest              # all 116 tests
python -m pytest -m api       # only API tests
python -m pytest -m ui        # only UI tests
HEADED=1 python -m pytest -m ui   # watch the browser (PowerShell: $env:HEADED=1)
```

## Quality gates

Every pull request runs the same gates as CI. `main` is protected: a change is merged only
through a pull request with all checks green ([workflow](CONTRIBUTING.md)).

| Gate | Tool | Fails when | Run locally |
|---|---|---|---|
| Lint | Ruff (pycodestyle, pyflakes, import order, bugbear) | style errors, unused code, likely bugs | `ruff check .` |
| Unit / API / UI tests | pytest + Playwright, in parallel | any test fails | `python -m pytest -m unit` (or `api`, `ui`) |
| Coverage | pytest-cov | line coverage of `app/` < 90 % | `python -m pytest --cov` |
| Traceability | own pytest plugin | a test points to an unknown requirement | part of every run |
| Quality KPIs | [`tools/kpi_report.py`](tools/kpi_report.py) | pass rate or requirement coverage < 100 % | `python -m tools.kpi_report --junit reports/junit.xml --traceability reports/traceability.json` |

The coverage gate already paid off: it showed that the redirect of the battery detail page
for logged-out users was never tested, and a test was added (QA-3).

Reports are written to `reports/`: `junit.xml`, `traceability.md` and, for failed UI
tests, `failures/*.png` and `failures/*-trace.zip`.

To try the app manually: `python -m app.app` → http://127.0.0.1:5000
(users: `tester / battery123` = editor, `viewer / readonly1` = read-only).

## Requirements coverage

| ID | Requirement | Test levels |
|---|---|---|
| REQ-001 | SoH = measured / nominal × 100, one decimal | unit, API |
| REQ-002 | Status thresholds OK / WARNING / CRITICAL | unit, API, UI |
| REQ-003 | Implausible measurements are rejected | unit, API, UI |
| REQ-004 | Token authentication, 401 on invalid credentials | API |
| REQ-005 | Only editors may record measurements | API, UI |
| REQ-006 | API responses follow the JSON schema | API |
| REQ-007 | Filter by status | API, UI |
| REQ-008 | Login / logout, error on wrong credentials | UI |
| REQ-009 | New measurement updates SoH and status in the UI | UI |
| REQ-010 | Unknown battery → 404 | API, UI |
| REQ-011 | Measurement history, newest first (built test-first) | API, UI |

## Next steps

- Visual regression and accessibility checks (axe-core)
- Load test of the API (Locust)
- An AI-assisted step that proposes new negative test cases from the requirements,
  reviewed by a human before they are added
