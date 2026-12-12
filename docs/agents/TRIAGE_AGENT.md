# AI agent: CI failure triage (QA-6)

When a test job fails, someone has to decide **what kind of failure it is** before anything
else happens: a real product bug goes to the developers, a broken test goes back to QA,
a flaky test is rerun and quarantined, an infrastructure problem goes to whoever owns CI.
In many QA teams this triage is manual work. This agent does the first pass in seconds.

## Design: the LLM proposes, deterministic code verifies

```mermaid
flowchart LR
    J[JUnit report<br>+ rerun + traceability] --> E[Extract evidence<br>exception, file:line, rerun result]
    E --> R[Rule-based verdict]
    E --> L[LLM verdict<br>local Ollama model]
    L --> G{Guardrail:<br>valid JSON,<br>allowed values?}
    G -- no --> R
    G -- yes --> D{Decision<br>rules decide,<br>LLM reviews}
    R --> D
    D --> S[Summary in the CI job]
    D --> B[Bug report drafts<br>human reviews before filing]
```

| Principle | How it is implemented |
|---|---|
| Rules decide, the LLM reviews | The rules decide whenever they recognise a failure; the LLM decides only what no rule matches. Changed after the [evaluation](EVALUATION.md) showed that letting the LLM overrule the rules lowered accuracy from 94.4 % to 83.3 % |
| Never trust free text | The model must answer in JSON with allowed categories; anything else is rejected and the rule-based verdict is used |
| Disagreement is visible | When rules and LLM disagree, or confidence is low, the failure is marked *needs human review* |
| Human in the loop | The agent never files issues; it writes drafts with a ready `gh issue create` command |
| No data leaves the machine | The real model runs locally through Ollama; CI uses an offline mock, so no API key or secret is needed |
| The agent is tested too | unit tests on real broken builds + an [evaluation](EVALUATION.md) on 18 labelled failures, guarded against regressions in CI |

## Categories

| Category | Typical evidence | Goes to |
|---|---|---|
| `PRODUCT_BUG` | assertion on a value returned by the app; exception raised in `app/`; missing field in an API response | Developers (bug draft, severity Major) |
| `TEST_BUG` | `NameError`/`ImportError` in `tests/`; import of a module that is not a dependency; locator matched no element; unknown fixture or requirement | QA (bug draft, severity Minor) |
| `FLAKY` | passes on rerun of the same commit (high confidence); timeout (low confidence) | QA – stabilise or quarantine |
| `ENVIRONMENT` | connection refused, browser missing, a *declared* dependency not installed | CI / infrastructure – no bug draft |
| `UNKNOWN` | nothing matched | Human |

## Run it

In CI it runs automatically when a test job fails (job summary + `reports/triage/` artifact).

Locally, with the offline mock:

```powershell
python -m agents.triage --junit tests/data/triage/product_bug.xml --out reports/triage
```

With a local model ([Ollama](https://ollama.com), free, runs on your machine):

```powershell
winget install Ollama.Ollama
ollama pull llama3.1
$env:QA_AGENT_LLM = "ollama"            # optional: $env:QA_AGENT_MODEL = "llama3.1"
python -m agents.triage --junit tests/data/triage/test_bug_locator.xml --out reports/triage
```

Output: `reports/triage/summary.md`, `triage.json` and `drafts/BUG-xx.md`.

## Limits

- Classification is a first pass, not a decision: `needs human review` must be respected.
- A wrong expected value in a test looks like a product bug; only a human who knows the
  requirement can tell. The bug draft therefore links the requirement ID.
- Accuracy is measured on 18 labelled failures from intentionally broken builds:
  [EVALUATION.md](EVALUATION.md) (rules and agent: 94.4 %, llama3.1 alone: 83.3 %, one known limit).
