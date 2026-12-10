# KPIs – Battery Fleet Monitor

We measure two things: **is the product useful** (product KPIs) and **can we trust a release**
(quality KPIs). Quality KPIs are calculated automatically on every CI run by
[`tools/kpi_report.py`](../../tools/kpi_report.py) and shown in the job summary of the
`coverage` job; the raw numbers are kept as `reports/kpis.json` (artifact) for trends.

## Quality KPIs (automated, every CI run)

| KPI | Formula | Target | Type | Data source |
|---|---|---|---|---|
| **Pass rate** | passed ÷ executed tests (skipped excluded) | 100 % on `main` | Gate | `reports/junit.xml` |
| **Requirement coverage** | requirements with ≥ 1 test and all tests passed ÷ all requirements | 100 % | Gate | `reports/traceability.json` |
| **Line coverage** | covered lines ÷ executable lines in `app/` | ≥ 90 % | Gate | `reports/coverage.xml` |
| **Flaky tests** | tests whose result differs between two runs of the same commit | 0 | Signal | `junit-rerun.xml` vs `junit.xml` |
| **Suite duration** | sum of test durations | ≤ 120 s | Signal | `reports/junit.xml` |
| **Slowest tests** | top 5 by duration | – | Info | `reports/junit.xml` |
| **Test distribution** | tests per level (unit / API / UI) | more unit than UI | Info | `reports/junit.xml` |

*Gate* = the pipeline fails and the pull request cannot be merged.
*Signal* = shown with ✅/❌, discussed in the sprint review, does not block.

**Why requirement coverage and not only line coverage?** Line coverage shows which code ran,
not whether the behaviour the product owner asked for is verified. A requirement without a
passing test is a release risk even at 100 % line coverage.

## Delivery KPIs (sprint review, from GitHub)

| KPI | Formula | Target | Source |
|---|---|---|---|
| **Lead time for changes** | PR opened → merged | < 1 day | Pull requests |
| **Change failure rate** | merges to `main` followed by a red `main` build ÷ all merges | 0 % | Actions history |
| **Sprint commitment** | story points done ÷ committed | ≥ 80 % | Project board |
| **Escaped defects** | bugs found after merge to `main` | 0 | Issues with label `bug` |

## Product KPIs (after go-live – defined now, measured later)

| KPI | Formula | Target | Why it matters |
|---|---|---|---|
| **Time to detect CRITICAL** | time from measurement to CRITICAL status visible on the dashboard | < 1 min | A degraded battery must never be found late |
| **Rejected entry rate** | rejected measurements ÷ all submitted | < 5 % | Shows data quality and whether validation helps users |
| **Batteries reviewed per week** | distinct batteries with a new measurement per week | 100 % of fleet / month | Shows that the fleet is actually monitored |
