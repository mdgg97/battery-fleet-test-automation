"""Shared fixtures: live server, API client, Playwright browser, traceability report."""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path

import pytest
import requests
from werkzeug.serving import make_server

from app.app import create_app

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
REQUIREMENTS = json.loads((ROOT / "docs" / "requirements.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- live server
@pytest.fixture(scope="session")
def base_url() -> str:
    """Start the system under test once per session on a free port."""
    server = make_server("127.0.0.1", 0, create_app(testing=True), threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(autouse=True)
def reset_state(request):
    """Every test starts from the same seed data -> tests are independent."""
    if "base_url" in request.fixturenames or "page" in request.fixturenames:
        url = request.getfixturevalue("base_url")
        requests.post(f"{url}/api/test/reset", timeout=5).raise_for_status()


# ---------------------------------------------------------------- API client
class ApiClient:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.session = requests.Session()

    def login(self, username: str, password: str) -> requests.Response:
        resp = self.session.post(f"{self.base_url}/api/login",
                                 json={"username": username, "password": password}, timeout=5)
        if resp.ok:
            self.session.headers["Authorization"] = f"Bearer {resp.json()['token']}"
        return resp

    def get(self, path: str, **kwargs) -> requests.Response:
        return self.session.get(f"{self.base_url}{path}", timeout=5, **kwargs)

    def post(self, path: str, **kwargs) -> requests.Response:
        return self.session.post(f"{self.base_url}{path}", timeout=5, **kwargs)


@pytest.fixture
def api(base_url) -> ApiClient:
    """Unauthenticated client."""
    return ApiClient(base_url)


@pytest.fixture
def editor_api(api) -> ApiClient:
    assert api.login("tester", "battery123").status_code == 200
    return api


@pytest.fixture
def viewer_api(base_url) -> ApiClient:
    client = ApiClient(base_url)
    assert client.login("viewer", "readonly1").status_code == 200
    return client


# ---------------------------------------------------------------- Playwright
@pytest.fixture(scope="session")
def browser():
    from playwright.sync_api import sync_playwright

    headed = os.getenv("HEADED") == "1"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not headed, slow_mo=300 if headed else 0)
        yield browser
        browser.close()


@pytest.fixture
def page(browser, base_url, request):
    """Fresh browser context per test; screenshot + trace are kept when a test fails."""
    context = browser.new_context(base_url=base_url)
    context.tracing.start(screenshots=True, snapshots=True)
    page = context.new_page()
    page.set_default_timeout(5000)
    yield page
    failed = getattr(request.node, "rep_call", None) and request.node.rep_call.failed
    if failed:
        out = REPORTS / "failures"
        out.mkdir(parents=True, exist_ok=True)
        name = request.node.name.replace("/", "_")
        page.screenshot(path=str(out / f"{name}.png"), full_page=True)
        context.tracing.stop(path=str(out / f"{name}-trace.zip"))
    else:
        context.tracing.stop()
    context.close()


# ---------------------------------------------------------------- traceability
def pytest_configure(config):
    config.addinivalue_line("markers", "req(*ids): requirement IDs covered by the test")
    config._trace = {}


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, f"rep_{rep.when}", rep)
    if rep.when == "call" or (rep.when == "setup" and rep.outcome != "passed"):
        for marker in item.iter_markers("req"):
            for req_id in marker.args:
                if req_id in REQUIREMENTS:
                    item.config._trace.setdefault(req_id, []).append((item.nodeid, rep.outcome))


def pytest_runtest_setup(item):
    """A test that points to an unknown requirement fails visibly (it shows up in the JUnit
    report and the triage agent sees it) instead of aborting the whole session."""
    for marker in item.iter_markers("req"):
        unknown = [r for r in marker.args if r not in REQUIREMENTS]
        if unknown:
            pytest.fail(f"unknown requirement {', '.join(unknown)} (see docs/requirements.json)",
                        pytrace=False)


def pytest_sessionfinish(session):
    trace = session.config._trace
    if not trace:
        return
    suite = session.config.option.markexpr  # e.g. "ui" when run with -m ui
    title = f"# Requirement -> Test Traceability Matrix ({suite or 'all'} tests)"
    lines = [title, "",
             "| Requirement | Description | Tests | Result |", "|---|---|---|---|"]
    for req_id, text in REQUIREMENTS.items():
        results = trace.get(req_id, [])
        if suite and not results:
            continue  # partial run: only show requirements touched by this suite
        if not results:
            verdict = "⚠️ NOT COVERED"
        elif all(r == "passed" for _, r in results):
            verdict = "✅ PASS"
        else:
            verdict = "❌ FAIL"
        lines.append(f"| {req_id} | {text} | {len(results)} | {verdict} |")
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "traceability.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # machine-readable copy for the KPI report (QA-5)
    data = {req_id: [{"test": t, "outcome": o} for t, o in trace.get(req_id, [])]
            for req_id in REQUIREMENTS}
    (REPORTS / "traceability.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
