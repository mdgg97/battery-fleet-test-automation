"""QA-4 / REQ-011 - measurement history through the API.
Written before the implementation (TDD): these tests were red first."""

import json
from pathlib import Path

import pytest
from jsonschema import validate

pytestmark = pytest.mark.api

SCHEMA = json.loads((Path(__file__).parent.parent / "schemas" / "measurement.json").read_text())
HISTORY = "/api/batteries/BAT-001/measurements"


def record(client, value):
    return client.post(HISTORY, json={"measured_capacity_ah": value})


@pytest.mark.req("REQ-011")
def test_new_battery_history_contains_initial_measurement(editor_api):
    resp = editor_api.get(HISTORY)
    assert resp.status_code == 200
    history = resp.json()
    assert len(history) == 1
    assert history[0]["measured_capacity_ah"] == 2.85
    assert history[0]["soh_percent"] == 95.0


@pytest.mark.req("REQ-011", "REQ-006")
def test_history_entries_match_contract(editor_api):
    record(editor_api, 2.4)
    for entry in editor_api.get(HISTORY).json():
        validate(instance=entry, schema=SCHEMA)


@pytest.mark.req("REQ-011")
def test_history_is_newest_first(editor_api):
    assert record(editor_api, 2.8).status_code == 201
    assert record(editor_api, 2.6).status_code == 201
    history = editor_api.get(HISTORY).json()
    assert [e["measured_capacity_ah"] for e in history] == [2.6, 2.8, 2.85]
    assert history[0]["soh_percent"] == 86.7
    assert history[0]["recorded_at"] >= history[1]["recorded_at"] >= history[2]["recorded_at"]


@pytest.mark.req("REQ-011", "REQ-003")
@pytest.mark.parametrize("payload", [{"measured_capacity_ah": 0}, {"measured_capacity_ah": "x"}, {}])
def test_rejected_measurements_are_not_stored(editor_api, payload):
    assert editor_api.post(HISTORY, json=payload).status_code in (400, 422)
    assert len(editor_api.get(HISTORY).json()) == 1


@pytest.mark.req("REQ-011", "REQ-005")
def test_viewer_can_read_history(viewer_api):
    resp = viewer_api.get(HISTORY)
    assert resp.status_code == 200
    assert len(resp.json()) == 1


@pytest.mark.req("REQ-011", "REQ-004")
def test_history_requires_token(api):
    assert api.get(HISTORY).status_code == 401


@pytest.mark.req("REQ-011", "REQ-010")
def test_history_of_unknown_battery_returns_404(editor_api):
    assert editor_api.get("/api/batteries/BAT-999/measurements").status_code == 404


@pytest.mark.req("REQ-011")
def test_histories_are_kept_per_battery(editor_api):
    record(editor_api, 2.5)
    assert len(editor_api.get("/api/batteries/BAT-002/measurements").json()) == 1
