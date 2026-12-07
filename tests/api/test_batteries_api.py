"""Functional, contract (JSON schema) and negative tests for the battery API."""

import json
from pathlib import Path

import pytest
from jsonschema import validate

pytestmark = pytest.mark.api

SCHEMA = json.loads((Path(__file__).parent.parent / "schemas" / "battery.json").read_text())


@pytest.mark.req("REQ-006")
def test_list_matches_contract(editor_api):
    resp = editor_api.get("/api/batteries")
    assert resp.status_code == 200
    assert resp.headers["Content-Type"].startswith("application/json")
    batteries = resp.json()
    assert len(batteries) == 4
    for battery in batteries:
        validate(instance=battery, schema=SCHEMA)


@pytest.mark.req("REQ-001", "REQ-002", "REQ-006")
def test_single_battery_has_calculated_soh(editor_api):
    resp = editor_api.get("/api/batteries/BAT-002")
    assert resp.status_code == 200
    body = resp.json()
    validate(instance=body, schema=SCHEMA)
    assert body["soh_percent"] == 75.0
    assert body["status"] == "WARNING"


@pytest.mark.req("REQ-007")
@pytest.mark.parametrize("status, expected_ids", [
    ("OK", {"BAT-001", "BAT-004"}),
    ("warning", {"BAT-002"}),          # filter is case-insensitive
    ("CRITICAL", {"BAT-003"}),
    ("UNKNOWN", set()),
])
def test_filter_by_status(editor_api, status, expected_ids):
    resp = editor_api.get("/api/batteries", params={"status": status})
    assert resp.status_code == 200
    assert {b["id"] for b in resp.json()} == expected_ids


@pytest.mark.req("REQ-001", "REQ-002")
def test_measurement_updates_soh_and_status(editor_api):
    resp = editor_api.post("/api/batteries/BAT-001/measurements", json={"measured_capacity_ah": 2.0})
    assert resp.status_code == 201
    assert resp.json()["soh_percent"] == 66.7
    assert resp.json()["status"] == "CRITICAL"
    # read-after-write: the change is persisted
    assert editor_api.get("/api/batteries/BAT-001").json()["status"] == "CRITICAL"


@pytest.mark.req("REQ-003")
@pytest.mark.parametrize("payload, expected_status", [
    ({"measured_capacity_ah": 0}, 422),
    ({"measured_capacity_ah": -2}, 422),
    ({"measured_capacity_ah": 3.61}, 422),   # > 120 % of 3.0 Ah
    ({"measured_capacity_ah": "2.5"}, 400),  # wrong type
    ({"measured_capacity_ah": True}, 400),   # bool is not a number here
    ({}, 400),                               # missing field
])
def test_invalid_measurements_are_rejected(editor_api, payload, expected_status):
    resp = editor_api.post("/api/batteries/BAT-001/measurements", json=payload)
    assert resp.status_code == expected_status
    assert "error" in resp.json()
    assert editor_api.get("/api/batteries/BAT-001").json()["measured_capacity_ah"] == 2.85


@pytest.mark.req("REQ-010")
@pytest.mark.parametrize("method, path", [
    ("get", "/api/batteries/BAT-999"),
    ("post", "/api/batteries/BAT-999/measurements"),
])
def test_unknown_battery_returns_404(editor_api, method, path):
    kwargs = {"json": {"measured_capacity_ah": 1.0}} if method == "post" else {}
    resp = getattr(editor_api, method)(path, **kwargs)
    assert resp.status_code == 404
