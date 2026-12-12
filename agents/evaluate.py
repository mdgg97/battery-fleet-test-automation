"""Evaluation of the triage agent (QA-6).

Runs the agent on a labelled set of real failures (agents/eval/) – every case comes from an
intentionally broken build – and compares three verdicts with the expected category:

- rules only
- LLM only (the model's own answer, before any guardrail or override)
- final decision of the agent (rules + LLM + guardrail)

    python -m agents.evaluate                       # offline mock (LLM answers like the rules)
    python -m agents.evaluate --llm ollama          # local model through Ollama
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from agents.llm import LLMClient, make_llm
from agents.triage import CATEGORIES, classify_by_rules, parse_failures, passed_tests, rules_as_llm, triage

EVAL_DIR = Path(__file__).parent / "eval"


@dataclass
class CaseResult:
    id: str
    expected: str
    rules: str
    llm: str | None
    final: str
    needs_review: bool
    seconds: float
    mutation: str


def load_cases(eval_dir: Path = EVAL_DIR) -> list[dict]:
    return json.loads((eval_dir / "labels.json").read_text(encoding="utf-8"))


def evaluate(llm: LLMClient, eval_dir: Path = EVAL_DIR) -> list[CaseResult]:
    results = []
    for case in load_cases(eval_dir):
        failure = parse_failures(eval_dir / "cases" / f"{case['id']}.xml")[0]
        if case.get("rerun"):
            failure.passed_on_rerun = failure.test_id in passed_tests(eval_dir / "cases" / case["rerun"])
        rules = classify_by_rules(failure).category
        start = time.perf_counter()
        decision = triage(failure, llm)
        results.append(CaseResult(case["id"], case["expected"], rules, decision.llm_category,
                                  decision.category, decision.needs_human_review,
                                  round(time.perf_counter() - start, 2), case["mutation"]))
    return results


def accuracy(results: list[CaseResult], attr: str) -> float:
    return round(100 * sum(getattr(r, attr) == r.expected for r in results) / len(results), 1)


def recall_by_category(results: list[CaseResult]) -> dict[str, str]:
    out = {}
    for cat in CATEGORIES:
        cases = [r for r in results if r.expected == cat]
        if cases:
            out[cat] = f"{sum(r.final == cat for r in cases)}/{len(cases)}"
    return out


def to_markdown(results: list[CaseResult], model: str) -> str:
    n = len(results)
    wrong_final = [r for r in results if r.final != r.expected]
    silent_errors = [r for r in wrong_final if not r.needs_review]
    lines = [
        "# Triage agent – evaluation", "",
        f"**Model:** `{model}` · **Cases:** {n} real failures from intentionally broken builds "
        "([labels](../../agents/eval/labels.json))", "",
        "| Metric | Value |", "|---|---|",
        f"| Accuracy – rules only | {accuracy(results, 'rules')} % |",
        f"| Accuracy – LLM only | {accuracy(results, 'llm')} % |",
        f"| Accuracy – agent (rules + LLM + guardrail) | **{accuracy(results, 'final')} %** |",
        f"| Flagged for human review | {sum(r.needs_review for r in results)}/{n} |",
        f"| Wrong **and not** flagged (silent errors) | {len(silent_errors)}/{n} |",
        f"| Average time per failure | {round(sum(r.seconds for r in results) / n, 2)} s |", "",
        "**Recall per category (agent):** "
        + " · ".join(f"{c}: {v}" for c, v in recall_by_category(results).items()), "",
        "| Case | Mutation | Expected | Rules | LLM | Agent | Review |", "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        mark = "✅" if r.final == r.expected else "❌"
        lines.append(f"| {r.id} | {r.mutation} | {r.expected} | {r.rules} | {r.llm or 'rejected'} | "
                     f"{mark} {r.final} | {'👀' if r.needs_review else ''} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate the triage agent on the labelled set.")
    parser.add_argument("--llm", choices=["mock", "ollama"], help="overrides QA_AGENT_LLM")
    parser.add_argument("--out", type=Path, default=Path("reports/eval/evaluation.md"))
    args = parser.parse_args(argv)
    llm = make_llm(rules_as_llm, args.llm)
    model = llm.name if llm.name == "mock" else f"ollama/{getattr(llm, 'model', '?')}"
    results = evaluate(llm)
    report = to_markdown(results, model)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(report, encoding="utf-8")
    args.out.with_suffix(".json").write_text(json.dumps([asdict(r) for r in results], indent=2),
                                             encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
