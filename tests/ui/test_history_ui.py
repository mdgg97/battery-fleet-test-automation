"""QA-4 / REQ-011 - measurement history in the UI (features/measurement_history.feature).
Written before the implementation (TDD): these tests were red first."""

import pytest
from playwright.sync_api import expect

from tests.ui.pages.battery_detail_page import BatteryDetailPage

pytestmark = pytest.mark.ui


@pytest.mark.req("REQ-011")
def test_history_lists_measurements_newest_first(page, logged_in_as):
    logged_in_as()
    detail = BatteryDetailPage(page).open("BAT-001")
    detail.record_measurement("2.8")
    expect(detail.message).to_have_text("Measurement saved")
    detail.record_measurement("2.6")
    expect(detail.message).to_have_text("Measurement saved")

    expect(detail.history_rows).to_have_count(3)
    expect(detail.history_capacity(0)).to_have_text("2.6 Ah")
    expect(detail.history_soh(0)).to_have_text("86.7 %")
    expect(detail.history_capacity(2)).to_have_text("2.85 Ah")


@pytest.mark.req("REQ-011", "REQ-003")
def test_rejected_measurement_is_not_in_history(page, logged_in_as):
    logged_in_as()
    detail = BatteryDetailPage(page).open("BAT-001")
    detail.record_measurement("0")
    expect(detail.error).to_be_visible()
    expect(detail.history_rows).to_have_count(1)


@pytest.mark.req("REQ-011", "REQ-005")
def test_viewer_sees_history(page, logged_in_as):
    logged_in_as("viewer", "readonly1")
    detail = BatteryDetailPage(page).open("BAT-003")
    expect(detail.history_rows).to_have_count(1)
    expect(detail.history_capacity(0)).to_have_text("3.2 Ah")
