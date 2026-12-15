# Sprint 1 – Review

**Sprint:** 8–15 December 2026 · **Release:** `v0.1.0`

## Sprint goal

> Every change to Battery Fleet Monitor goes through an automated quality pipeline
> that blocks bad code, reports quality KPIs, and uses an AI agent to triage failures.

**Result: reached.** Since PR #9 nothing reaches `main` without a pull request and five green
checks; KPIs are calculated on every run; failed test jobs are triaged automatically.

## Delivered

| Item | Points | Delivered by | Outcome |
|---|---|---|---|
| QA-1 Board, labels, templates | 2 | setup script | GitHub Project, 12 labels, issue and PR templates |
| QA-2 User stories + Gherkin | 3 | commit `4793c8e` | 8 user stories, 7 feature files tagged with requirement IDs |
| QA-3 Quality gates, protected `main` | 5 | [#9](https://github.com/mdgg97/battery-fleet-test-automation/pull/9) | lint, 3 test suites, coverage ≥ 90 %; the coverage report found an untested redirect |
| QA-4 Measurement history (TDD) | 5 | [#10](https://github.com/mdgg97/battery-fleet-test-automation/pull/10) | 13 failing tests first, then the feature; new API endpoint with JSON schema |
| QA-5 Quality KPIs | 5 | [#11](https://github.com/mdgg97/battery-fleet-test-automation/pull/11) | pass rate, requirement coverage, coverage, flaky tests, duration in every CI run |
| QA-6 AI failure triage agent + evaluation | 8 | [#12](https://github.com/mdgg97/battery-fleet-test-automation/pull/12), [#13](https://github.com/mdgg97/battery-fleet-test-automation/pull/13) | 94.4 % on 18 labelled failures; LLM role changed after measurement |
| QA-8 Review, retro, release | 2 | this PR | `v0.1.0`, changelog |
| **Committed and done** | **30 / 30** | | **100 % of the commitment** |

**Not delivered:** QA-7 (AI agent: user story → test cases, 5 points, stretch) → moved to Sprint 2.

## Burndown (story points)

```mermaid
xychart-beta
    title "Sprint 1 burndown"
    x-axis ["Day 0", "Day 1", "Day 2", "Day 3", "Day 4", "Day 5", "Day 6", "Day 7"]
    y-axis "Points left" 0 --> 30
    line [30, 25, 20, 15, 10, 10, 2, 0]
    line [30, 25.7, 21.4, 17.1, 12.9, 8.6, 4.3, 0]
```

Second line = ideal. Day 5 is flat because QA-6 (8 points) was only done after its evaluation on day 6.

## Quality KPIs at the end of the sprint

| KPI | Start of sprint | End of sprint | Target |
|---|---|---|---|
| Automated tests | 62 | **116** (58 unit · 35 API · 23 UI) | – |
| Pass rate on `main` | 100 % | 100 % | 100 % |
| Requirement coverage | 10/10 | 11/11 (100 %) | 100 % |
| Line coverage gate | none | ≥ 90 %, green on every merge | ≥ 90 % |
| Flaky tests | not measured | 0 | 0 |
| Full suite duration | ~7 s | 8.8 s | ≤ 120 s |
| Quality gates before merge | 0 | 5 (lint, unit, API, UI, coverage + KPIs) | – |

## Delivery KPIs

| KPI | Value | Comment |
|---|---|---|
| Pull requests merged into `main` | 5 (#9–#13) | every one with all checks green |
| PR opened → merged | 2–9 min | solo project: no reviewer wait time – see retro |
| Change failure rate | 0 % | no red `main` build after a merge |
| Escaped defects | 0 | no issue with label `bug` after merge |

## Defects found during the sprint

| Found by | Defect | Fixed in |
|---|---|---|
| Boundary value test (sprint 0) | 3.6 Ah = 120 % rejected because of floating point | `app/domain.py` |
| Coverage report | redirect of the detail page for logged-out users never tested | #9 |
| Agent evaluation | test with an unknown requirement ID aborted the session without a JUnit failure – CI red, triage blind | #13 |
| Agent evaluation | letting the LLM overrule the rules lowered accuracy from 94.4 % to 83.3 % | #13 (decision policy v2) |

## Demo (5 minutes)

1. **Board** – the sprint on GitHub Projects, all committed cards in *Done*.
2. **Pull request #10** – two commits: 13 red tests, then the feature (TDD).
3. **Actions → coverage job → Summary** – the KPI table and the traceability matrix.
4. **Agent** – `python -m agents.triage --junit tests/data/triage/test_bug_locator.xml`
   classifies a broken locator as a test bug and writes a bug draft.
5. **Evaluation** – [EVALUATION.md](../../agents/EVALUATION.md): rules vs. llama3.1, and why the LLM
   became a reviewer instead of the decider.
