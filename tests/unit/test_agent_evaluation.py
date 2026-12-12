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
