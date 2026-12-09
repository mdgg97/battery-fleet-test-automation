"""End-to-end tests for login / logout."""

import pytest
from playwright.sync_api import expect

from tests.ui.pages.login_page import LoginPage

pytestmark = pytest.mark.ui


@pytest.mark.req("REQ-008")
def test_successful_login_shows_dashboard(page, logged_in_as):
    dashboard = logged_in_as("tester", "battery123")
    expect(dashboard.current_user).to_have_text("tester")
    expect(dashboard.rows).to_have_count(4)


@pytest.mark.req("REQ-008")
@pytest.mark.parametrize("username, password", [
    ("tester", "wrong-password"),
    ("nobody", "battery123"),
    ("", ""),
])
def test_wrong_credentials_show_error(page, username, password):
    login = LoginPage(page).open()
    login.login(username, password)
    expect(login.error).to_have_text("Invalid username or password")
    assert not page.url.endswith("/dashboard")   # user stays on the login page


@pytest.mark.req("REQ-008")
def test_dashboard_requires_login(page):
    page.goto("/dashboard")
    expect(LoginPage(page).submit).to_be_visible()


@pytest.mark.req("REQ-008")
def test_detail_page_requires_login(page):
    """Gap found by the coverage report (QA-3): this redirect was never tested."""
    page.goto("/battery/BAT-001")
    expect(LoginPage(page).submit).to_be_visible()


@pytest.mark.req("REQ-008")
def test_logout_ends_session(page, logged_in_as):
    dashboard = logged_in_as()
    dashboard.logout()
    page.goto("/dashboard")
    expect(LoginPage(page).submit).to_be_visible()
