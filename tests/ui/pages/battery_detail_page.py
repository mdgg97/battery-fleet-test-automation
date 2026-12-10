from playwright.sync_api import Page


class BatteryDetailPage:
    def __init__(self, page: Page):
        self.page = page
        self.battery_id = page.get_by_test_id("battery-id")
        self.soh = page.get_by_test_id("soh")
        self.status = page.get_by_test_id("status")
        self.capacity_input = page.get_by_test_id("capacity-input")
        self.save_button = page.get_by_test_id("save-measurement")
        self.error = page.get_by_test_id("form-error")
        self.message = page.get_by_test_id("form-message")
        self.read_only_hint = page.get_by_test_id("read-only-hint")
        self.back_link = page.get_by_test_id("back")
        self.history_rows = page.get_by_test_id("history-row")

    def history_capacity(self, index: int):
        return self.history_rows.nth(index).get_by_test_id("history-capacity")

    def history_soh(self, index: int):
        return self.history_rows.nth(index).get_by_test_id("history-soh")

    def open(self, battery_id: str) -> "BatteryDetailPage":
        self.page.goto(f"/battery/{battery_id}")
        return self

    def record_measurement(self, capacity: str) -> None:
        self.capacity_input.fill(capacity)
        self.save_button.click()
