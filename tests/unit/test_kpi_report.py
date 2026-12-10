"""Unit tests for the KPI report (QA-5): the tooling that measures quality is tested too."""

import json

import pytest

from tools.kpi_report import (
    build_report,
    evaluate,
    flaky_tests,
    main,
    parse_junit,
    pass_rate,
    requirement_coverage,
)

pytestmark = pytest.mark.unit

JUNIT = """<?xml version="1.0" encoding="utf-8"?>
<testsuites><testsuite name="pytest" tests="4">
  <testcase classname="tests.unit.test_a" name="test_ok" time="0.01"/>
  <testcase classname="tests.api.test_b" name="test_ok" time="0.20"/>
  <testcase classname="tests.ui.test_c" name="test_fails" time="1.50"><failure message="x"/></testcase>
  <testcase classname="tests.ui.test_c" name="test_skipped" time="0"><skipped message="y"/></testcase>
</testsuite></testsuites>"""

RERUN = JUNIT.replace('<failure message="x"/>', "")   # test_fails passes on the second run


@pytest.fixture
def junit(tmp_path):
    path = tmp_path / "junit.xml"
    path.write_text(JUNIT)
    return path


def test_parse_junit_outcomes_and_levels(junit):
    results = {r.id: r for r in parse_junit(junit)}
    assert results["tests.ui.test_c::test_fails"].outcome == "failed"
    assert results["tests.ui.test_c::test_skipped"].outcome == "skipped"
    assert results["tests.api.test_b::test_ok"].level == "api"


def test_pass_rate_ignores_skipped_tests(junit):
    assert pass_rate(parse_junit(junit)) == 66.7


def test_pass_rate_of_empty_run_is_zero():
    assert pass_rate([]) == 0.0


@pytest.mark.parametrize("trace, expected, uncovered", [
    ({"REQ-1": [{"outcome": "passed"}], "REQ-2": [{"outcome": "passed"}]}, 100.0, []),
    ({"REQ-1": [{"outcome": "passed"}], "REQ-2": []}, 50.0, ["REQ-2"]),
    ({"REQ-1": [{"outcome": "passed"}, {"outcome": "failed"}]}, 0.0, ["REQ-1"]),
    ({}, 0.0, []),
])
def test_requirement_coverage(trace, expected, uncovered):
    assert requirement_coverage(trace) == (expected, uncovered)


def test_flaky_test_is_detected_between_two_runs(junit, tmp_path):
    rerun = tmp_path / "rerun.xml"
    rerun.write_text(RERUN)
    assert flaky_tests(parse_junit(junit), parse_junit(rerun)) == ["tests.ui.test_c::test_fails"]


def test_report_flags_kpis_below_target(junit):
    report = build_report(parse_junit(junit), {"REQ-1": []}, coverage=85.0)
    status = {name: ok for name, _, _, ok in evaluate(report)}
    assert status == {"Pass rate": False, "Requirement coverage": False,
                      "Suite duration": True, "Line coverage": False}


def test_enforce_returns_exit_code_1_when_gates_fail(junit, tmp_path, capsys):
    trace = tmp_path / "trace.json"
    trace.write_text(json.dumps({"REQ-1": [{"test": "t", "outcome": "passed"}]}))
    out = tmp_path / "kpis.json"
    assert main(["--junit", str(junit), "--traceability", str(trace), "--out", str(out)]) == 0
    assert main(["--junit", str(junit), "--traceability", str(trace), "--out", str(out), "--enforce"]) == 1
    assert json.loads(out.read_text())["tests_total"] == 4
    assert "## Quality KPIs" in capsys.readouterr().out
