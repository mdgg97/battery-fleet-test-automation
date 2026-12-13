# Triage agent – evaluation

**Model:** `replay of EVALUATION_OLLAMA.json with the current decision policy` · **Cases:** 18 real failures from intentionally broken builds ([labels](../../agents/eval/labels.json))

| Metric | Value |
|---|---|
| Accuracy – rules only | 94.4 % |
| Accuracy – LLM only | 83.3 % |
| Accuracy – agent (rules + LLM + guardrail) | **94.4 %** |
| Flagged for human review | 2/18 |
| Wrong **and not** flagged (silent errors) | 1/18 |
| Average time per failure | 0.0 s |

**Recall per category (agent):** PRODUCT_BUG: 7/7 · TEST_BUG: 6/7 · FLAKY: 2/2 · ENVIRONMENT: 2/2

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
| t_requirement | test marked with a requirement ID that does not exist | TEST_BUG | TEST_BUG | PRODUCT_BUG | ✅ TEST_BUG | 👀 |
| t_import_typo | typo in an import in a test module (module 'jsonschemaa') | TEST_BUG | TEST_BUG | TEST_BUG | ✅ TEST_BUG |  |
| e_server | system under test not reachable (connection refused) | ENVIRONMENT | ENVIRONMENT | ENVIRONMENT | ✅ ENVIRONMENT |  |
| e_browser | Playwright browser not installed on the runner | ENVIRONMENT | ENVIRONMENT | ENVIRONMENT | ✅ ENVIRONMENT |  |
| f_rerun | random backend latency; the same test passed on a second run | FLAKY | FLAKY | FLAKY | ✅ FLAKY |  |
| f_timeout | random backend latency; timeout, no second run available | FLAKY | FLAKY | ENVIRONMENT | ✅ FLAKY | 👀 |
