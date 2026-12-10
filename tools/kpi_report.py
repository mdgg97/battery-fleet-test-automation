"""Quality KPI report (QA-5).

Reads the reports of a CI run and calculates the quality KPIs defined in docs/process/KPIS.md.
Writes a Markdown table (for the GitHub job summary) and reports/kpis.json (for trends).

    python -m tools.kpi_report --junit reports/junit.xml --rerun-junit reports/junit-rerun.xml \
        --traceability reports/traceability.json --coverage reports/coverage.xml --enforce
"""

from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

# KPI targets – keep in sync with docs/process/KPIS.md
TARGETS = {
    "pass_rate": 100.0,              # %  (gate)
    "requirement_coverage": 100.0,   # %  (gate)
    "line_coverage": 90.0,           # %  (gate in the coverage step)
    "suite_duration_s": 120.0,       # s
    "flaky_tests": 0,                # count
}


@dataclass(frozen=True)
class TestResult:
    id: str
    level: str      # unit / api / ui
    outcome: str    # passed / failed / skipped
    duration: float


def parse_junit(path: Path) -> list[TestResult]:
    results = []
    for case in ET.parse(path).getroot().iter("testcase"):
        classname = case.get("classname", "")
        parts = classname.split(".")
        level = parts[1] if len(parts) > 1 and parts[0] == "tests" else "other"
        if case.find("failure") is not None or case.find("error") is not None:
            outcome = "failed"
        elif case.find("skipped") is not None:
            outcome = "skipped"
        else:
            outcome = "passed"
        results.append(TestResult(f"{classname}::{case.get('name')}", level, outcome,
                                  float(case.get("time", 0))))
    return results


def pass_rate(results: list[TestResult]) -> float:
    executed = [r for r in results if r.outcome != "skipped"]
    if not executed:
        return 0.0
    return round(100 * sum(r.outcome == "passed" for r in executed) / len(executed), 1)


def requirement_coverage(trace: dict[str, list[dict]]) -> tuple[float, list[str]]:
    """A requirement counts as covered when it has at least one test and all its tests passed."""
    if not trace:
        return 0.0, []
    uncovered = [req for req, tests in trace.items()
                 if not tests or any(t["outcome"] != "passed" for t in tests)]
    return round(100 * (len(trace) - len(uncovered)) / len(trace), 1), uncovered


def flaky_tests(first: list[TestResult], second: list[TestResult]) -> list[str]:
    """Tests whose outcome differs between two runs of the same commit."""
    before = {r.id: r.outcome for r in first}
    return sorted(r.id for r in second if r.id in before and before[r.id] != r.outcome)


def line_coverage(path: Path) -> float:
    return round(float(ET.parse(path).getroot().get("line-rate", 0)) * 100, 1)


def build_report(results, trace, coverage=None, rerun=None) -> dict:
    req_cov, uncovered = requirement_coverage(trace)
    levels = {}
    for r in results:
        levels[r.level] = levels.get(r.level, 0) + 1
    report = {
        "tests_total": len(results),
        "tests_by_level": dict(sorted(levels.items())),
        "pass_rate": pass_rate(results),
        "requirement_coverage": req_cov,
        "requirements_not_covered": uncovered,
        "suite_duration_s": round(sum(r.duration for r in results), 1),
        "slowest_tests": [{"test": r.id, "seconds": round(r.duration, 2)}
                          for r in sorted(results, key=lambda r: r.duration, reverse=True)[:5]],
        "line_coverage": coverage,
        "flaky_tests": None if rerun is None else len(flaky_tests(results, rerun)),
        "flaky_test_ids": [] if rerun is None else flaky_tests(results, rerun),
    }
    return report


def evaluate(report: dict) -> list[tuple[str, str, str, bool]]:
    """Return rows (KPI, value, target, ok)."""
    rows = [
        ("Pass rate", f"{report['pass_rate']} %", "100 %",
         report["pass_rate"] >= TARGETS["pass_rate"]),
        ("Requirement coverage", f"{report['requirement_coverage']} %", "100 %",
         report["requirement_coverage"] >= TARGETS["requirement_coverage"]),
        ("Suite duration", f"{report['suite_duration_s']} s", f"≤ {TARGETS['suite_duration_s']:.0f} s",
         report["suite_duration_s"] <= TARGETS["suite_duration_s"]),
    ]
    if report["line_coverage"] is not None:
        rows.append(("Line coverage", f"{report['line_coverage']} %", f"≥ {TARGETS['line_coverage']:.0f} %",
                     report["line_coverage"] >= TARGETS["line_coverage"]))
    if report["flaky_tests"] is not None:
        rows.append(("Flaky tests (2 runs, same commit)", str(report["flaky_tests"]), "0",
                     report["flaky_tests"] <= TARGETS["flaky_tests"]))
    return rows


def to_markdown(report: dict) -> str:
    lines = ["## Quality KPIs", "", "| KPI | Value | Target | Status |", "|---|---|---|---|"]
    for name, value, target, ok in evaluate(report):
        lines.append(f"| {name} | {value} | {target} | {'✅' if ok else '❌'} |")
    by_level = ", ".join(f"{k}: {v}" for k, v in report["tests_by_level"].items())
    lines += ["", f"**Tests:** {report['tests_total']} ({by_level})"]
    if report["requirements_not_covered"]:
        lines.append(f"**Requirements not covered:** {', '.join(report['requirements_not_covered'])}")
    if report["flaky_test_ids"]:
        lines.append(f"**Flaky:** {', '.join(report['flaky_test_ids'])}")
    lines += ["", "**Slowest tests**", "", "| Test | s |", "|---|---|"]
    lines += [f"| `{t['test']}` | {t['seconds']} |" for t in report["slowest_tests"]]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--junit", type=Path, required=True)
    parser.add_argument("--traceability", type=Path, required=True)
    parser.add_argument("--coverage", type=Path)
    parser.add_argument("--rerun-junit", type=Path)
    parser.add_argument("--out", type=Path, default=Path("reports/kpis.json"))
    parser.add_argument("--enforce", action="store_true",
                        help="exit 1 if pass rate or requirement coverage is below target")
    args = parser.parse_args(argv)

    report = build_report(
        parse_junit(args.junit),
        json.loads(args.traceability.read_text(encoding="utf-8")),
        coverage=line_coverage(args.coverage) if args.coverage and args.coverage.exists() else None,
        rerun=parse_junit(args.rerun_junit) if args.rerun_junit and args.rerun_junit.exists() else None,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(to_markdown(report))

    gates_ok = (report["pass_rate"] >= TARGETS["pass_rate"]
                and report["requirement_coverage"] >= TARGETS["requirement_coverage"])
    return 0 if gates_ok or not args.enforce else 1


if __name__ == "__main__":
    sys.exit(main())
