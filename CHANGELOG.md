# Changelog

All notable changes to this project. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
versions follow [Semantic Versioning](https://semver.org/).

## [0.1.0] – 2026-12-15 – Sprint 1

### Added
- **Measurement history** (REQ-011): every battery keeps its accepted measurements, newest first;
  `GET /api/batteries/<id>/measurements` with a JSON schema; history table on the detail page.
  Built test-first. (#10)
- **Quality gates in CI**: Ruff lint, unit/API/UI suites in parallel, line coverage ≥ 90 %,
  protected `main` (pull request + green checks). (#9)
- **Quality KPIs on every CI run**: pass rate, requirement coverage, line coverage, flaky tests
  (two runs of the same commit), duration; the build fails if pass rate or requirement coverage
  drop below 100 %. (#11)
- **AI failure triage agent**: classifies failed tests as product bug, test bug, flaky or
  environment; rules decide, a local LLM (Ollama) reviews; bug report drafts for a human. (#12)
- **Agent evaluation** on 18 labelled failures from intentionally broken builds, with replay of
  recorded LLM answers. (#13)
- Product documentation: product brief, user stories, Gherkin acceptance criteria, KPI definitions,
  Definition of Ready/Done, contribution workflow, sprint plan, review and retrospective.

### Changed
- Triage decision policy v2: the LLM no longer overrules rule verdicts (accuracy 83.3 % → 94.4 %). (#13)

### Fixed
- A test marked with an unknown requirement ID now fails visibly instead of aborting the session
  without a JUnit failure. (#13)
- 3.6 Ah on a 3.0 Ah cell (exactly 120 %) was rejected because of floating-point arithmetic.

## [0.0.1] – 2026-12-07 – Sprint 0

### Added
- Battery Fleet Monitor (Flask web UI + REST API) as the system under test.
- Test framework: pytest, Playwright with Page Objects, API contract tests with JSON Schema,
  requirement traceability matrix, GitHub Actions.
