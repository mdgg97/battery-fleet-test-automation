"""The evaluation set and harness of the triage agent (QA-6) are tested as well."""

import pytest

from agents.evaluate import EVAL_DIR, accuracy, evaluate, load_cases, to_markdown
from agents.llm import MockLLM
from agents.triage import CATEGORIES, rules_as_llm

pytestmark = pytest.mark.unit


def test_every_labelled_case_has_a_report_and_a_valid_label():
    cases = load_cases()
    assert len(cases) >= 18
    for case in cases:
        assert case["expected"] in CATEGORIES
        assert (EVAL_DIR / "cases" / f"{case['id']}.xml").exists()
        if "rerun" in case:
            assert (EVAL_DIR / "cases" / case["rerun"]).exists()


def test_rules_do_not_regress_on_the_evaluation_set():
    """Regression guard: rule changes must not lower the accuracy measured in docs/agents/EVALUATION.md."""
    results = evaluate(MockLLM(rules_as_llm))
    assert accuracy(results, "rules") >= 94.4
    wrong = {r.id for r in results if r.final != r.expected}
    assert wrong <= {"t_expected"}          # known limit: a wrong expected value looks like a product bug


def test_report_contains_metrics_and_every_case():
    results = evaluate(MockLLM(rules_as_llm))
    report = to_markdown(results, "mock")
    assert "Accuracy – agent" in report and "silent errors" in report
    assert all(f"| {r.id} |" in report for r in results)


def test_invalid_llm_answers_do_not_break_the_agent():
    results = evaluate(MockLLM(lambda s, p: "no idea"))
    assert all(r.llm is None for r in results)
    assert accuracy(results, "final") == accuracy(results, "rules")


def test_replay_of_recorded_llm_answers_uses_the_current_policy():
    """llama3.1 answers recorded on a developer machine: with policy v2 the agent is as good as
    the rules (94.4 %) although the model alone is worse (83.3 %)."""
    recorded = {"t_requirement": "PRODUCT_BUG", "f_timeout": "ENVIRONMENT", "t_expected": "PRODUCT_BUG"}
    results = evaluate(None, recorded=recorded)
    by_id = {r.id: r for r in results}
    assert by_id["t_requirement"].final == "TEST_BUG" and by_id["t_requirement"].needs_review
    assert by_id["f_timeout"].final == "FLAKY" and by_id["f_timeout"].needs_review
    assert by_id["p_role"].llm is None                     # not recorded -> treated as rejected
    assert accuracy(results, "final") == 94.4
