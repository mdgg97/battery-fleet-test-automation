from playwright.sync_api import Page


class DashboardPage:
    def __init__(self, page: Page):
        self.page = page
        self.heading = page.get_by_role("heading", name="Battery fleet")
        self.current_user = page.get_by_test_id("current-user")
        self.logout_link = page.get_by_test_id("logout")
        self.status_filter = page.get_by_test_id("status-filter")
        self.rows = page.get_by_test_id("battery-row")
        self.empty_state = page.get_by_test_id("empty-state")

    def open(self) -> "DashboardPage":
        self.page.goto("/dashboard")
        return self

    def row(self, battery_id: str):
        return self.page.locator(f'[data-testid="battery-row"][data-id="{battery_id}"]')

    def status_of(self, battery_id: str) -> str:
        return self.row(battery_id).get_by_test_id("status").inner_text()

    def filter_by(self, status: str) -> None:
        with self.page.expect_navigation():
            self.status_filter.select_option(status)

    def visible_ids(self) -> list[str]:
        return [row.get_attribute("data-id") for row in self.rows.all()]

    def open_battery(self, battery_id: str) -> None:
        self.row(battery_id).get_by_test_id("battery-link").click()

    def logout(self) -> None:
        self.logout_link.click()
