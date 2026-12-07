"""End-to-end tests for the dashboard and the measurement workflow."""

import re

import pytest
from playwright.sync_api import expect

from tests.ui.pages.battery_detail_page import BatteryDetailPage

pytestmark = pytest.mark.ui


@pytest.mark.req("REQ-002")
@pytest.mark.parametrize("battery_id, status", [
    ("BAT-001", "OK"), ("BAT-002", "WARNING"), ("BAT-003", "CRITICAL"), ("BAT-004", "OK"),
])
def test_dashboard_shows_correct_status(logged_in_as, battery_id, status):
    dashboard = logged_in_as()
    assert dashboard.status_of(battery_id) == status


@pytest.mark.req("REQ-007")
@pytest.mark.parametrize("status, expected", [
    ("OK", ["BAT-001", "BAT-004"]),
    ("WARNING", ["BAT-002"]),
    ("CRITICAL", ["BAT-003"]),
])
def test_filter_dashboard_by_status(logged_in_as, status, expected):
    dashboard = logged_in_as()
    dashboard.filter_by(status)
    expect(dashboard.rows).to_have_count(len(expected))
    assert dashboard.visible_ids() == expected


@pytest.mark.req("REQ-009", "REQ-002")
def test_new_measurement_updates_status_end_to_end(page, logged_in_as):
    """User journey: dashboard -> detail -> record measurement -> back to dashboard."""
    dashboard = logged_in_as()
    dashboard.open_battery("BAT-001")

    detail = BatteryDetailPage(page)
    expect(detail.battery_id).to_have_text("BAT-001")
    expect(detail.status).to_have_text("OK")

    detail.record_measurement("2.2")             # 2.2 / 3.0 = 73.3 %
    expect(detail.message).to_have_text("Measurement saved")
    expect(detail.soh).to_have_text("73.3 %")
    expect(detail.status).to_have_text("WARNING")
    expect(detail.status).to_have_class(re.compile(r"\bWARNING\b"))

    detail.back_link.click()
    assert dashboard.status_of("BAT-001") == "WARNING"


@pytest.mark.req("REQ-003")
@pytest.mark.parametrize("value, error", [
    ("abc", "Please enter a number"),
    ("0", "measured capacity must be greater than 0"),
    ("3.7", "measured capacity is above 120 % of nominal capacity"),
])
def test_invalid_measurement_shows_error(page, logged_in_as, value, error):
    logged_in_as()
    detail = BatteryDetailPage(page).open("BAT-001")
    detail.record_measurement(value)
    expect(detail.error).to_have_text(error)
    expect(detail.soh).to_have_text("95.0 %")   # unchanged


@pytest.mark.req("REQ-005")
def test_viewer_sees_read_only_detail_page(page, logged_in_as):
    logged_in_as("viewer", "readonly1")
    detail = BatteryDetailPage(page).open("BAT-002")
    expect(detail.read_only_hint).to_be_visible()
    expect(detail.capacity_input).to_have_count(0)


@pytest.mark.req("REQ-010")
def test_unknown_battery_page_returns_404(page, logged_in_as):
    logged_in_as()
    response = page.goto("/battery/BAT-999")
    assert response.status == 404
