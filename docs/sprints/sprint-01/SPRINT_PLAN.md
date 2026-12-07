# Sprint 1 – Plan

| | |
|---|---|
| **Sprint length** | 1 week (7 evenings) |
| **Team** | Deniz (QA engineer / product owner role) + Claude (pair programmer) |
| **Board** | GitHub Projects – columns: Backlog → Ready → In progress → In review → Done |
| **Ceremonies** | Planning (day 1) · daily stand-up note · review + demo and retrospective (day 7) |

## Sprint goal

> **Every change to Battery Fleet Monitor goes through an automated quality pipeline
> that blocks bad code, reports quality KPIs, and uses an AI agent to triage failures.**

## How we work (modern SaaS practices)

| Practice | What we do in this repo |
|---|---|
| Increment planning with PO and QA | Sprint planning with story points and a capacity check (as in quarterly PI planning) |
| Everything is a ticket | Each backlog item is a GitHub Issue with acceptance criteria; nothing is merged without an issue |
| Short-lived branches + pull requests | `feature/QA-x-short-name` branch → PR → checks → review → merge into `main` |
| Shift-left quality | Tests are written before or with the code (TDD for the new feature) |
| Quality gates | CI must be green (lint, unit, API, UI, coverage threshold) before merging |
| Traceability | Requirement → user story → test → result, generated on every run |
| Measure, do not guess | Quality KPIs and delivery metrics (DORA-style) are calculated automatically |
| AI with a human in the loop | Agents propose; a human reviews before anything is merged or filed |
| Show the result | Sprint review: status of quality presented to stakeholders, with demo |

## Sprint backlog

| ID | User story | Points | Priority |
|---|---|---|---|
| QA-1 | As a team, we want a project board, issue and PR templates and labels, so that all work is visible and consistent. | 2 | Must |
| QA-2 | As the PO, I want the MVP written as user stories with Gherkin acceptance criteria, so that dev and QA share one definition of "done". | 3 | Must |
| QA-3 | As a team, we want quality gates in CI (lint, coverage threshold, required checks on `main`), so that broken code cannot be merged. | 5 | Must |
| QA-4 | As a fleet manager, I want to see the measurement history of a battery, so that I can see how fast it degrades. *(new feature, built with TDD)* | 5 | Must |
| QA-5 | As a QA lead, I want quality KPIs calculated from every CI run, so that I can report quality with numbers. | 5 | Must |
| QA-6 | As a QA engineer, I want an AI agent that classifies CI failures (product bug / test bug / flaky) and drafts an issue, so that triage takes minutes instead of hours. | 8 | Must |
| QA-7 | As a QA engineer, I want an AI agent that drafts test cases from a user story, validated before use, so that test design starts faster. | 5 | Stretch |
| QA-8 | As a team, we want a sprint review, retrospective and release `v0.1.0` with changelog, so that the sprint ends with a shippable increment. | 2 | Must |

**Committed:** 30 points (QA-1 … QA-6, QA-8) · **Stretch:** 5 points (QA-7)

## Day-by-day plan

| Day | Focus | Items |
|---|---|---|
| 1 | Sprint planning, board, templates, user stories | QA-1, QA-2 |
| 2 | Quality gates and branch protection | QA-3 |
| 3 | New feature with TDD: tests first (red) → code (green) → PR review | QA-4 |
| 4 | Quality KPIs in CI | QA-5 |
| 5 | AI triage agent: design + first version | QA-6 |
| 6 | AI triage agent: evaluation on real failures · stretch QA-7 | QA-6, QA-7 |
| 7 | Sprint review + demo, retrospective, release `v0.1.0` | QA-8 |

## Daily stand-up

One short entry per day in [STANDUP.md](STANDUP.md): *done yesterday · plan today · blockers*.

## Risks

| Risk | Mitigation |
|---|---|
| Only ~1–2 hours per evening | QA-7 is stretch; scope is cut, not quality |
| LLM API cost / access | Agent works with a provider-agnostic interface; small eval set |
| Flaky UI tests | Playwright auto-waiting, no `sleep`, isolated test data |
