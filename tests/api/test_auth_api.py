"""API authentication and authorization tests."""

import pytest

pytestmark = pytest.mark.api


@pytest.mark.req("REQ-004")
def test_login_returns_token_and_role(api):
    resp = api.login("tester", "battery123")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["token"]) == 32
    assert body["role"] == "editor"


@pytest.mark.req("REQ-004")
@pytest.mark.parametrize("username, password", [
    ("tester", "wrong"),
    ("unknown", "battery123"),
    ("", ""),
    (None, None),
])
def test_invalid_credentials_return_401(api, username, password):
    assert api.login(username, password).status_code == 401


@pytest.mark.req("REQ-004")
@pytest.mark.parametrize("header", [None, "Bearer ", "Bearer invalid-token", "Basic abc"])
def test_requests_without_valid_token_are_rejected(api, header):
    headers = {"Authorization": header} if header else {}
    resp = api.get("/api/batteries", headers=headers)
    assert resp.status_code == 401
    assert resp.json() == {"error": "unauthorized"}


@pytest.mark.req("REQ-005")
def test_viewer_cannot_record_measurement(viewer_api):
    resp = viewer_api.post("/api/batteries/BAT-001/measurements", json={"measured_capacity_ah": 2.5})
    assert resp.status_code == 403
    # the data must stay unchanged
    assert viewer_api.get("/api/batteries/BAT-001").json()["measured_capacity_ah"] == 2.85
