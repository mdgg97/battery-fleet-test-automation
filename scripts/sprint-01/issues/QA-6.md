## User story
As a QA engineer, I want an AI agent that classifies CI failures (product bug / test bug / flaky) and drafts an issue, so that triage takes minutes instead of hours.

## Acceptance criteria
- [ ] Agent reads the JUnit report and failure evidence of a CI run
- [ ] It classifies each failure and explains why
- [ ] It drafts a bug report using the bug template; a human reviews before anything is filed
- [ ] It is evaluated on a small set of real, intentionally broken builds; accuracy is reported
- [ ] Works with a provider-agnostic LLM interface; no secrets in the repository

## Details
- **Story points:** 8
- **Sprint:** 1
- **Plan:** docs/sprints/sprint-01/SPRINT_PLAN.md
