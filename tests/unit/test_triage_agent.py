"""Unit tests for the CI failure triage agent (QA-6).
The JUnit samples in tests/data/triage come from real, intentionally broken builds."""

import json
from pathlib import Path

import pytest

from agents import llm as llm_module
from agents.llm import MockLLM, OllamaLLM, make_llm
from agents.triage import (
    Failure,
    classify_by_rules,
    node_id,
    parse_failures,
    parse_llm_answer,
    run,
    triage,
)

pytestmark = pytest.mark.unit
DATA = Path(__file__).parent.parent / "data" / "triage"


def first_failure(name: str) -> Failure:
    return parse_failures(DATA / name)[0]


@pytest.mark.parametrize("sample, category, confidence", [
    ("product_bug.xml", "PRODUCT_BUG", "medium"),          # threshold changed in app/domain.py
    ("test_bug_nameerror.xml", "TEST_BUG", "high"),        # typo in the test
    ("test_bug_locator.xml", "TEST_BUG", "medium"),        # wrong data-testid in a page object
    ("environment.xml", "ENVIRONMENT", "high"),            # system under test not reachable
])
def test_rules_classify_real_broken_builds(sample, category, confidence):
    verdict = classify_by_rules(first_failure(sample))
    assert (verdict.category, verdict.confidence) == (category, confidence)


def test_test_bug_points_to_the_line_in_the_test():
    assert first_failure("test_bug_nameerror.xml").location == ("tests/api/test_auth_api.py", 14, "NameError")


def test_timeout_without_rerun_is_probably_flaky():
    verdict = classify_by_rules(first_failure("flaky_run1.xml"))
    assert (verdict.category, verdict.confidence) == ("FLAKY", "low")


def test_passing_on_rerun_is_hard_evidence_for_flaky(tmp_path):
    results = run(DATA / "flaky_run1.xml", tmp_path, rerun=DATA / "flaky_run2.xml")
    assert results[0].category == "FLAKY"
    assert results[0].confidence == "high"


@pytest.mark.parametrize("raw", [
    "not json",
    '["PRODUCT_BUG"]',
    '{"category": "MAYBE_BUG", "confidence": "high", "reason": "x"}',
    '{"category": "TEST_BUG", "confidence": "very", "reason": "x"}',
    '{"category": "TEST_BUG", "confidence": "high", "reason": ""}',
])
def test_guardrail_rejects_invalid_llm_answers(raw):
    assert parse_llm_answer(raw) is None


def test_rejected_llm_answer_falls_back_to_rules():
    result = triage(first_failure("test_bug_nameerror.xml"), MockLLM(lambda s, p: "I think it is a bug"))
    assert result.category == "TEST_BUG"
    assert "rejected by the guardrail" in result.reason


def answer(category, confidence="high"):
    return MockLLM(lambda s, p: json.dumps({"category": category, "confidence": confidence,
                                            "reason": "model says so"}))


def test_rules_decide_and_llm_disagreement_is_flagged_for_review():
    """Policy v2: the LLM cannot overrule a rule it disagrees with – it can only ask a human."""
    result = triage(first_failure("product_bug.xml"), answer("TEST_BUG"))
    assert result.category == "PRODUCT_BUG"
    assert result.llm_category == "TEST_BUG"
    assert result.needs_human_review is True


def test_llm_decides_when_no_rule_matches():
    unknown = Failure("tests.api.test_x::test_y", "failure", "something odd happened", "")
    result = triage(unknown, answer("ENVIRONMENT", "medium"))
    assert result.rule_category == "UNKNOWN"
    assert result.category == "ENVIRONMENT"
    assert "decided by the LLM" in result.reason


def test_hard_evidence_beats_the_llm():
    result = triage(first_failure("environment.xml"), answer("PRODUCT_BUG"))
    assert result.category == "ENVIRONMENT"
    assert result.needs_human_review is True


def test_agreement_with_high_confidence_needs_no_review():
    result = triage(first_failure("test_bug_nameerror.xml"), answer("TEST_BUG"))
    assert result.needs_human_review is False


def test_run_writes_report_and_only_drafts_real_bugs(tmp_path):
    trace = tmp_path / "traceability.json"
    trace.write_text(json.dumps({"REQ-002": [{"test": "tests/unit/test_soh_domain.py::"
                                              "test_soh_classification_boundaries[80.0-OK]",
                                              "outcome": "failed"}]}))
    results = run(DATA / "product_bug.xml", tmp_path / "out", traceability=trace)
    assert results[0].requirements == ["REQ-002"]
    draft = (tmp_path / "out" / "drafts" / "BUG-01.md").read_text()
    assert "Severity:** Major" in draft and "REQ-002" in draft
    assert "review before filing" in draft
    assert json.loads((tmp_path / "out" / "triage.json").read_text())[0]["category"] == "PRODUCT_BUG"

    run(DATA / "environment.xml", tmp_path / "env")
    assert not (tmp_path / "env" / "drafts").exists()       # infrastructure is not a product bug


def test_green_build_has_nothing_to_triage(tmp_path):
    assert run(DATA / "flaky_run2.xml", tmp_path) == []
    assert "No failed tests" in (tmp_path / "summary.md").read_text()


def test_node_id_keeps_dots_in_parameters():
    assert node_id("tests.unit.test_a::test_b[69.9-OK]") == "tests/unit/test_a.py::test_b[69.9-OK]"


def test_ollama_client_sends_json_request(monkeypatch):
    sent = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"message": {"content": '{"category": "FLAKY"}'}}

    def fake_post(url, json, timeout):
        sent.update(url=url, body=json)
        return FakeResponse()

    monkeypatch.setattr(llm_module.requests, "post", fake_post)
    client = OllamaLLM(model="llama3.1", base_url="http://localhost:11434/")
    assert client.complete("sys", "prompt") == '{"category": "FLAKY"}'
    assert sent["url"] == "http://localhost:11434/api/chat"
    assert sent["body"]["format"] == "json" and sent["body"]["options"]["temperature"] == 0
    assert client.calls[0].prompt == "prompt"


def test_backend_selection(monkeypatch):
    monkeypatch.delenv("QA_AGENT_LLM", raising=False)
    assert make_llm(lambda s, p: "").name == "mock"
    monkeypatch.setenv("QA_AGENT_LLM", "ollama")
    assert make_llm(lambda s, p: "").name == "ollama"
    with pytest.raises(ValueError):
        make_llm(lambda s, p: "", "gpt-x")


@pytest.mark.parametrize("module, category", [
    ("jsonschema", "ENVIRONMENT"),     # declared in requirements.txt but not installed
    ("jsonschemaa", "TEST_BUG"),       # not a dependency at all: typo in the import
])
def test_missing_module_is_judged_by_declared_dependencies(module, category):
    f = Failure("tests.api.test_x", "error", "collection failure",
                f"E   ModuleNotFoundError: No module named '{module}'")
    assert classify_by_rules(f).category == category


def test_schema_violation_is_a_product_bug():
    f = Failure("tests.api.test_x::test_y", "failure",
                "jsonschema.exceptions.ValidationError: 'status' is a required property", "")
    assert classify_by_rules(f).category == "PRODUCT_BUG"
