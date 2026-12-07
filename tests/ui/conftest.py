import pytest

from tests.ui.pages.dashboard_page import DashboardPage
from tests.ui.pages.login_page import LoginPage


@pytest.fixture
def logged_in_as(page):
    """Log in through the UI and return the dashboard page object."""
    def _login(username: str = "tester", password: str = "battery123") -> DashboardPage:
        LoginPage(page).open().login(username, password)
        dashboard = DashboardPage(page)
        dashboard.heading.wait_for()
        return dashboard
    return _login
