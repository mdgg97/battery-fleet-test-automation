# Triage agent – evaluation

**Question:** how often does the triage agent put a failed test into the right category –
product bug, test bug, flaky or environment – and when it is wrong, does it at least say so?

## Method

- **18 labelled failures**, each produced by intentionally breaking a copy of this repository
  (7 product bugs, 7 test bugs, 2 environment problems, 2 flaky tests). The JUnit reports are
  real pytest/Playwright output, stored in [`agents/eval/cases/`](../../agents/eval/cases);
  labels and the mutation behind each case are in [`labels.json`](../../agents/eval/labels.json).
- Three verdicts are compared with the label: **rules only**, **LLM only** (the model's raw
  answer) and the **agent** (rules + LLM + guardrail, as it runs in CI).
- Besides accuracy, the most important number is **silent errors**: wrong *and* not flagged for
  human review. A triage tool that is wrong is acceptable; one that is wrong with confidence is not.
- Run it: `python -m agents.evaluate` (offline) or `python -m agents.evaluate --llm ollama`.

## Results – rules

| Version | Accuracy | Silent errors | What changed |
|---|---|---|---|
| Rules v1 | 83.3 % (15/18) | 2/18 | first version (QA-6) |
| Rules v2 | **94.4 % (17/18)** | 1/18 | two rule gaps found by this evaluation were fixed (see below) |

**Recall per category (v2):** PRODUCT_BUG 7/7 · TEST_BUG 6/7 · FLAKY 2/2 · ENVIRONMENT 2/2

> ⚠️ v2 was tuned on the same 18 cases, so 94.4 % is **not** an unbiased estimate.
> The next step is a hold-out set of new failures that the rules have never seen.

### What the evaluation found

| Case | v1 verdict | Problem | Fix in v2 |
|---|---|---|---|
| `p_contract` – API stopped returning a field | UNKNOWN | no rule for JSON schema violations | schema violation → PRODUCT_BUG |
| `t_import_typo` – `import jsonschemaa` | ENVIRONMENT | every `ModuleNotFoundError` was treated as a missing package | missing module that **is** a declared dependency → ENVIRONMENT; one that is **not** → TEST_BUG (typo) |
| `t_expected` – wrong expected value in a test | PRODUCT_BUG | indistinguishable from a real product bug without knowing the requirement | none – known limit, documented; this is where an LLM or a human is needed |

The evaluation also found a bug in our **own test tooling**: a test marked with an unknown
requirement ID aborted the whole pytest session without a failed test in the JUnit report –
CI turned red, but the triage agent saw nothing. The check now fails the test itself.

### Per case (rules v2, offline mock)

| Case | Mutation | Expected | Rules | LLM | Agent | Review |
|---|---|---|---|---|---|---|
| p_threshold | WARNING threshold changed from 80 % to 85 % in app/domain.py | PRODUCT_BUG | PRODUCT_BUG | PRODUCT_BUG | ✅ PRODUCT_BUG |  |
| p_rounding | SoH rounded to whole percent instead of one decimal | PRODUCT_BUG | PRODUCT_BUG | PRODUCT_BUG | ✅ PRODUCT_BUG |  |
| p_role | editor-only check removed: viewers can record measurements | PRODUCT_BUG | PRODUCT_BUG | PRODUCT_BUG | ✅ PRODUCT_BUG |  |
| p_message | UI confirmation text changed from 'Measurement saved' to 'Saved' | PRODUCT_BUG | PRODUCT_BUG | PRODUCT_BUG | ✅ PRODUCT_BUG |  |
| p_contract | API no longer returns the 'status' field (JSON schema violation) | PRODUCT_BUG | PRODUCT_BUG | PRODUCT_BUG | ✅ PRODUCT_BUG |  |
| p_crash | history endpoint looks up the wrong key and returns HTTP 500 | PRODUCT_BUG | PRODUCT_BUG | PRODUCT_BUG | ✅ PRODUCT_BUG |  |
| p_order | history stored oldest first instead of newest first | PRODUCT_BUG | PRODUCT_BUG | PRODUCT_BUG | ✅ PRODUCT_BUG |  |
| t_nameerror | typo in a variable name in an API test | TEST_BUG | TEST_BUG | TEST_BUG | ✅ TEST_BUG |  |
| t_locator | wrong data-testid in the LoginPage page object | TEST_BUG | TEST_BUG | TEST_BUG | ✅ TEST_BUG |  |
| t_expected | wrong expected value (87.6 instead of 86.7) in an API test | TEST_BUG | PRODUCT_BUG | PRODUCT_BUG | ❌ PRODUCT_BUG |  |
| t_attribute | typo in a Playwright method name (clik) in a page object | TEST_BUG | TEST_BUG | TEST_BUG | ✅ TEST_BUG |  |
| t_fixture | test asks for a fixture that does not exist | TEST_BUG | TEST_BUG | TEST_BUG | ✅ TEST_BUG |  |
| t_requirement | test marked with a requirement ID that does not exist | TEST_BUG | TEST_BUG | TEST_BUG | ✅ TEST_BUG |  |
| t_import_typo | typo in an import in a test module (module 'jsonschemaa') | TEST_BUG | TEST_BUG | TEST_BUG | ✅ TEST_BUG |  |
| e_server | system under test not reachable (connection refused) | ENVIRONMENT | ENVIRONMENT | ENVIRONMENT | ✅ ENVIRONMENT |  |
| e_browser | Playwright browser not installed on the runner | ENVIRONMENT | ENVIRONMENT | ENVIRONMENT | ✅ ENVIRONMENT |  |
| f_rerun | random backend latency; the same test passed on a second run | FLAKY | FLAKY | FLAKY | ✅ FLAKY |  |
| f_timeout | random backend latency; timeout, no second run available | FLAKY | FLAKY | FLAKY | ✅ FLAKY | 👀 |

## Results – local LLM (llama3.1 via Ollama)

Run on a developer laptop (CPU only): `python -m agents.evaluate --llm ollama`.
Raw output: [EVALUATION_OLLAMA.md](EVALUATION_OLLAMA.md).

| | Rules | LLM alone | Agent – policy v1 (LLM overrules rules) | Agent – policy v2 (rules decide, LLM reviews) |
|---|---|---|---|---|
| Accuracy | 94.4 % | 83.3 % | 83.3 % | **94.4 %** |
| Flagged for human review | – | – | 2/18 | 2/18 |
| Silent errors | – | – | 1/18 | 1/18 |
| Time per failure | ~0 s | 42.7 s | 42.7 s | 42.7 s |

### What we learned

1. **Adding the LLM made the agent worse.** In policy v1 the model had the last word whenever
   there was no hard evidence. It overruled two correct, confident rule verdicts:
   an unknown requirement ID (`t_requirement`, the model said product bug) and a timeout
   (`f_timeout`, the model said environment).
2. **The policy was changed based on this measurement (v2):** the rules decide whenever they
   recognise a failure; the LLM decides only what no rule matches, and otherwise acts as a
   *reviewer* – when it disagrees, a human looks. The v2 numbers come from replaying the
   recorded llama3.1 answers with the new policy
   (`python -m agents.evaluate --replay docs/agents/EVALUATION_OLLAMA.json`,
   [result](EVALUATION_OLLAMA_POLICY_V2.md)), so both policies are compared on the *same*
   model answers.
3. **Where the LLM still adds value:** both of its disagreements were flagged for review, and it
   is the fallback for failures the rules do not know (none in this set after rules v2).
   On the one case the rules get wrong (`t_expected`) the model is wrong too – neither can know
   the requirement behind an expected value.
4. **Cost:** ~43 s per failure on a CPU. Fine for a CI job that already failed, too slow
   to run on every test.

**Next:** a hold-out set of new failures, and giving the model the requirement text
(from `docs/requirements.json`) so it has a chance on cases like `t_expected`.
