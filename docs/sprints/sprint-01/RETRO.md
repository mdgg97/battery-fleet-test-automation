# Sprint 1 – Retrospective

## What went well

- **Measure before believing.** The evaluation showed that the LLM made the agent worse when it
  had the last word. Without the labelled set we would have shipped the weaker version.
- **The gates found real problems**, not only style issues: an untested redirect (coverage), a
  floating-point boundary bug (boundary value test), a blind spot in our own tooling (evaluation).
- **Small, finished increments.** Every day ended with something merged and green on `main`.
- **Commitment met:** 30 of 30 committed points; the stretch item was cut, not the quality.

## What did not go well

| Problem | Impact |
|---|---|
| Changes reached GitHub through git bundles and copy-paste of several commands at once | lost time; twice a command was pasted into an open prompt |
| Git's automatic cleanup on Windows asked again and again about folders it could not delete | confusing, interrupted the flow |
| PRs were merged 2–9 minutes after opening – nobody reviewed them | the PR step checked the pipeline, not the code |
| The local LLM needs ~43 s per failure on a CPU | fine for triage, too slow for anything per test |
| QA-6 (8 points) was too big for one day | flat burndown on day 5 |

## Actions for Sprint 2

| Action | Owner | Done when |
|---|---|---|
| Install the Claude GitHub app on the repository so pushes and PRs do not need bundles | Deniz | first Sprint 2 PR opened without a bundle |
| One command per box in all instructions | Claude | – |
| `git config gc.auto 0` in the repo, `GIT_ASK_YESNO=false` for the user (done) | Deniz | ✅ |
| Add a review step: a self-review checklist in the PR template plus an AI code review comment | Deniz + Claude | every Sprint 2 PR has a review |
| Split stories above 5 points before the sprint starts | team | no story > 5 points in Sprint 2 planning |
| Build a hold-out set of new failures for the triage agent | Claude | accuracy reported on unseen cases |
