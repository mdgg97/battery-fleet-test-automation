"""CI failure triage agent (QA-6).

Reads the JUnit report of a CI run and, for every failed test, decides whether it is a

- PRODUCT_BUG  – the application behaves wrongly
- TEST_BUG     – the test itself is wrong (typo, wrong locator, wrong fixture)
- FLAKY        – the same commit passes on another run, or the failure is timing-related
- ENVIRONMENT  – infrastructure problem (server not reachable, browser missing, …)
- UNKNOWN      – not enough evidence; a human decides

How it works – the LLM proposes, deterministic code verifies:
1. Rules extract hard evidence (exception type, file and line, rerun result) and classify.
2. The LLM (local Ollama model, or the offline mock in CI) classifies the same failure
   and must answer in a fixed JSON format; invalid answers are rejected.
3. The rules decide whenever they recognise the failure; the LLM decides only what no rule
   matches. When the LLM and the rules disagree, the failure is flagged for human review.
   (Policy v2 – v1 let the LLM overrule the rules and lowered accuracy from 94.4 % to 83.3 %.)
4. The agent never files anything: it writes bug report drafts that a human reviews.

    python -m agents.triage --junit reports/junit.xml --traceability reports/traceability.json
    QA_AGENT_LLM=ollama python -m agents.triage --junit reports/junit.xml   # local model
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path

from agents.llm import LLMClient, make_llm

CATEGORIES = ("PRODUCT_BUG", "TEST_BUG", "FLAKY", "ENVIRONMENT", "UNKNOWN")
CONFIDENCES = ("high", "medium", "low")

ENVIRONMENT_SIGNS = (
    "ConnectionError", "Connection refused", "Max retries exceeded", "Executable doesn't exist",
    "No space left on device", "Name or service not known", "BrowserType.launch",
)
REPO_ROOT = Path(__file__).resolve().parent.parent
MISSING_MODULE = re.compile(r"No module named '([\w.]+)'")


def declared_dependencies(root: Path = REPO_ROOT) -> set[str]:
    """Top-level module names of the packages listed in requirements*.txt."""
    names = set()
    for req in root.glob("requirements*.txt"):
        for line in req.read_text(encoding="utf-8").splitlines():
            line = line.split("#")[0].strip()
            if line and not line.startswith("-"):
                names.add(re.split(r"[<>=!~\[ ;]", line, maxsplit=1)[0].lower().replace("-", "_"))
    return names
# exceptions that, raised inside test code, almost always mean the test itself is broken
TEST_CODE_ERRORS = {"NameError": "high", "SyntaxError": "high", "ImportError": "high",
                    "UnboundLocalError": "high", "AttributeError": "medium", "TypeError": "medium"}
# exceptions that, raised inside test code, usually mean the API response changed
CONTRACT_ERRORS = ("KeyError", "IndexError")
LOCATION = re.compile(r"^(?P<file>[\w./\\-]+\.py):(?P<line>\d+): (?P<exc>\w+)", re.MULTILINE)


# --------------------------------------------------------------------------- input
@dataclass
class Failure:
    test_id: str            # tests.api.test_auth_api::test_login
    kind: str               # failure (assertion in the test) or error (setup/teardown)
    message: str
    details: str
    passed_on_rerun: bool = False
    requirements: list[str] = field(default_factory=list)

    @property
    def exception(self) -> str:
        loc = self.location
        if loc:
            return loc[2]
        match = re.match(r"(?:failed on \w+ with \")?([\w.]*\w)(?::|\")", self.message)
        return match.group(1).split(".")[-1] if match else ""

    @property
    def location(self) -> tuple[str, int, str] | None:
        """Last 'file.py:line: Exception' line of the traceback = where it was raised."""
        found = LOCATION.findall(self.details)
        return (found[-1][0].replace("\\", "/"), int(found[-1][1]), found[-1][2]) if found else None

    @property
    def text(self) -> str:
        return f"{self.message}\n{self.details}"


def parse_failures(junit: Path) -> list[Failure]:
    failures = []
    for case in ET.parse(junit).getroot().iter("testcase"):
        node = case.find("failure")
        kind = "failure"
        if node is None:
            node, kind = case.find("error"), "error"
        if node is None:
            continue
        failures.append(Failure(f"{case.get('classname')}::{case.get('name')}", kind,
                                node.get("message") or "", node.text or ""))
    return failures


def passed_tests(junit: Path) -> set[str]:
    return {f"{c.get('classname')}::{c.get('name')}"
            for c in ET.parse(junit).getroot().iter("testcase")
            if c.find("failure") is None and c.find("error") is None and c.find("skipped") is None}


def requirements_by_test(traceability: dict) -> dict[str, list[str]]:
    """traceability.json uses pytest node ids (tests/api/x.py::t); JUnit uses tests.api.x::t."""
    mapping: dict[str, list[str]] = {}
    for req, tests in traceability.items():
        for t in tests:
            path, _, name = t["test"].partition("::")
            mapping.setdefault(f"{path.removesuffix('.py').replace('/', '.')}::{name}", []).append(req)
    return mapping


# --------------------------------------------------------------------------- rules
@dataclass
class Verdict:
    category: str
    confidence: str
    reason: str
    hard_evidence: bool = False


def classify_by_rules(f: Failure) -> Verdict:
    if f.passed_on_rerun:
        return Verdict("FLAKY", "high", "The same commit passed this test on another run.", True)
    missing = MISSING_MODULE.search(f.text)
    if missing:
        module = missing.group(1).split(".")[0].lower()
        if module in declared_dependencies():
            return Verdict("ENVIRONMENT", "high", f"Declared dependency '{module}' is not installed "
                           "on the runner.", True)
        return Verdict("TEST_BUG", "high", f"The test imports '{module}', which is not a declared "
                       "dependency – most likely a typo in the import.")
    for sign in ENVIRONMENT_SIGNS:
        if sign in f.text:
            return Verdict("ENVIRONMENT", "high",
                           f"Infrastructure error ({sign}): the test could not reach the system "
                           "under test or its tools.", True)
    loc = f.location
    in_test_code = bool(loc and loc[0].startswith("tests/"))
    in_app_code = bool(loc and loc[0].startswith("app/"))
    if "fixture '" in f.text and "not found" in f.text:
        return Verdict("TEST_BUG", "high", "A fixture used by the test does not exist.")
    if "unknown requirement" in f.text:
        return Verdict("TEST_BUG", "high", "The test points to a requirement ID that does not exist.")
    if in_test_code and f.exception in TEST_CODE_ERRORS:
        return Verdict("TEST_BUG", TEST_CODE_ERRORS[f.exception],
                       f"{f.exception} raised inside the test code ({loc[0]}:{loc[1]}), "
                       "not in the application.")
    if in_test_code and f.exception in CONTRACT_ERRORS:
        return Verdict("PRODUCT_BUG", "medium",
                       f"{f.exception} while reading the response in the test: the API probably "
                       "no longer returns an expected field (contract change).")
    if "element(s) not found" in f.text or "strict mode violation" in f.text:
        return Verdict("TEST_BUG", "medium",
                       "The locator matched no element (or several). The page probably changed "
                       "or the selector is wrong – check the page object.")
    if re.search(r"Timeout \d+ms exceeded", f.text):
        return Verdict("FLAKY", "low", "Timing-related failure; rerun to confirm before filing a bug.")
    if "jsonschema.exceptions.ValidationError" in f.text:
        return Verdict("PRODUCT_BUG", "high",
                       "The API response violates its JSON schema (contract break).")
    if in_app_code:
        return Verdict("PRODUCT_BUG", "high",
                       f"{f.exception} raised inside the application ({loc[0]}:{loc[1]}).")
    if f.exception == "AssertionError" or "AssertionError" in f.message:
        return Verdict("PRODUCT_BUG", "medium",
                       "The application returned a value different from the expected one; "
                       "the test code itself ran correctly.")
    return Verdict("UNKNOWN", "low", "No rule matched; a human has to look at this failure.")


# --------------------------------------------------------------------------- LLM
SYSTEM_PROMPT = f"""You are a senior QA engineer triaging failed automated tests.
Classify the failure into exactly one category: {", ".join(CATEGORIES)}.
- PRODUCT_BUG: the application behaves wrongly.
- TEST_BUG: the test code, locator or fixture is wrong.
- FLAKY: timing or order dependent; passes on rerun.
- ENVIRONMENT: infrastructure (network, browser, dependencies).
- UNKNOWN: not enough evidence.
Answer ONLY with JSON: {{"category": "...", "confidence": "high|medium|low", "reason": "one sentence"}}"""


def build_prompt(f: Failure) -> str:
    loc = f.location
    return (f"Test: {f.test_id}\nKind: {f.kind}\nException: {f.exception or 'n/a'}\n"
            f"Raised in: {f'{loc[0]}:{loc[1]}' if loc else 'n/a'}\n"
            f"Passed on rerun: {'yes' if f.passed_on_rerun else 'no / not rerun'}\n"
            f"Message:\n{f.message[:800]}\n\nTraceback (end):\n{f.details[-1500:]}")


def parse_llm_answer(raw: str) -> Verdict | None:
    """Guardrail: accept only well-formed JSON with allowed values."""
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(data, dict):
        return None
    category = str(data.get("category", "")).upper()
    confidence = str(data.get("confidence", "")).lower()
    reason = str(data.get("reason", "")).strip()
    if category not in CATEGORIES or confidence not in CONFIDENCES or not reason:
        return None
    return Verdict(category, confidence, reason[:300])


def rules_as_llm(system: str, prompt: str) -> str:
    """Mock responder: offline stand-in that answers with the rule-based verdict."""
    fields = dict(re.findall(r"^(Test|Kind|Passed on rerun): (.*)$", prompt, re.MULTILINE))
    message = prompt.split("Message:\n", 1)[-1]
    f = Failure(fields.get("Test", ""), fields.get("Kind", "failure"), message, message,
                passed_on_rerun=fields.get("Passed on rerun") == "yes")
    v = classify_by_rules(f)
    return json.dumps({"category": v.category, "confidence": v.confidence, "reason": v.reason})


# --------------------------------------------------------------------------- decision
@dataclass
class Triage:
    test_id: str
    category: str
    confidence: str
    reason: str
    rule_category: str
    llm_category: str | None
    needs_human_review: bool
    requirements: list[str]
    location: str | None


def triage(f: Failure, llm: LLMClient) -> Triage:
    rule = classify_by_rules(f)
    llm_verdict = parse_llm_answer(llm.complete(SYSTEM_PROMPT, build_prompt(f)))
    # Decision policy v2 (changed after the evaluation, see docs/agents/EVALUATION.md):
    # the rules decide whenever they recognise the failure; the LLM decides only what the rules
    # cannot classify, and otherwise acts as a reviewer – a disagreement sends it to a human.
    if llm_verdict is None:
        final, note = rule, " (LLM answer rejected by the guardrail; rule-based verdict used)"
    elif rule.category == "UNKNOWN":
        final, note = llm_verdict, " (decided by the LLM: no rule matched)"
    else:
        final, note = rule, ""
    disagree = llm_verdict is not None and llm_verdict.category != rule.category
    loc = f.location
    return Triage(
        test_id=f.test_id, category=final.category, confidence=final.confidence,
        reason=final.reason + note, rule_category=rule.category,
        llm_category=llm_verdict.category if llm_verdict else None,
        needs_human_review=disagree or final.category == "UNKNOWN" or final.confidence == "low",
        requirements=f.requirements, location=f"{loc[0]}:{loc[1]}" if loc else None,
    )


# --------------------------------------------------------------------------- output
SEVERITY = {"PRODUCT_BUG": "Major", "TEST_BUG": "Minor", "FLAKY": "Minor"}
LABELS = {"PRODUCT_BUG": "bug", "TEST_BUG": "bug", "FLAKY": "bug"}


def node_id(test_id: str) -> str:
    """tests.api.test_auth_api::test_x[1.5] -> tests/api/test_auth_api.py::test_x[1.5]"""
    module, _, name = test_id.partition("::")
    return f"{module.replace('.', '/')}.py::{name}"


def bug_draft(t: Triage, f: Failure) -> str:
    short = t.test_id.split("::")[-1]
    first_line = (f.message.splitlines() or [""])[0][:90]
    title = f"BUG: {short} – {first_line}"
    reqs = ", ".join(t.requirements) or "n/a"
    return f"""---
title: "{title}"
labels: {LABELS[t.category]}
---
> Draft written by the triage agent – review before filing.
> File with: `gh issue create --title "{title}" --label {LABELS[t.category]} --body-file <this file>`

## Summary
{t.category.replace('_', ' ').lower()}: {t.reason}

## Steps to reproduce
1. `python -m pytest "{node_id(t.test_id)}"`

## Expected result
The test passes.

## Actual result
```
{f.message[:1200]}
```

## Details
- **Severity:** {SEVERITY[t.category]}
- **Requirement:** {reqs}
- **Raised in:** {t.location or 'n/a'}
- **Evidence:** CI artifacts (JUnit report; for UI tests screenshot + Playwright trace in `reports/failures/`)
- **Found by:** automated test `{t.test_id}`, triaged by the AI triage agent
  (rules: {t.rule_category}, LLM: {t.llm_category or 'rejected'}, needs human review: {t.needs_human_review})
"""


def summary_markdown(results: list[Triage], llm_name: str) -> str:
    if not results:
        return "## Failure triage\n\nNo failed tests. ✅\n"
    counts = {c: sum(r.category == c for r in results) for c in CATEGORIES}
    lines = ["## Failure triage (AI agent, review before acting)", "",
             f"Model: `{llm_name}` · " + " · ".join(f"{c}: {n}" for c, n in counts.items() if n), "",
             "| Test | Category | Confidence | Why | Review |", "|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| `{r.test_id}` | {r.category} | {r.confidence} | {r.reason} | "
                     f"{'👀 needed' if r.needs_human_review else '–'} |")
    return "\n".join(lines) + "\n"


def run(junit: Path, out: Path, rerun: Path | None = None, traceability: Path | None = None,
        llm: LLMClient | None = None) -> list[Triage]:
    llm = llm or make_llm(rules_as_llm)
    failures = parse_failures(junit)
    rerun_passed = passed_tests(rerun) if rerun and rerun.exists() else set()
    reqs = (requirements_by_test(json.loads(traceability.read_text(encoding="utf-8")))
            if traceability and traceability.exists() else {})
    for f in failures:
        f.passed_on_rerun = f.test_id in rerun_passed
        f.requirements = reqs.get(f.test_id, [])

    results = [triage(f, llm) for f in failures]
    out.mkdir(parents=True, exist_ok=True)
    (out / "triage.json").write_text(json.dumps([asdict(r) for r in results], indent=2), encoding="utf-8")
    drafts = out / "drafts"
    for i, (r, f) in enumerate(zip(results, failures, strict=True), 1):
        if r.category in SEVERITY:
            drafts.mkdir(exist_ok=True)
            (drafts / f"BUG-{i:02d}.md").write_text(bug_draft(r, f), encoding="utf-8")
    (out / "summary.md").write_text(summary_markdown(results, llm.name), encoding="utf-8")
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Classify failed tests and draft bug reports.")
    parser.add_argument("--junit", type=Path, required=True)
    parser.add_argument("--rerun-junit", type=Path)
    parser.add_argument("--traceability", type=Path)
    parser.add_argument("--out", type=Path, default=Path("reports/triage"))
    parser.add_argument("--llm", choices=["mock", "ollama"], help="overrides QA_AGENT_LLM")
    args = parser.parse_args(argv)
    llm = make_llm(rules_as_llm, args.llm)
    run(args.junit, args.out, args.rerun_junit, args.traceability, llm)
    print((args.out / "summary.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
