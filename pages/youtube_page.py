from playwright.sync_api import Page
from .base_page import BasePage


class YouTubePage(BasePage):
    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)
        from .object_repository import object_repository

        self.repository = object_repository
        self.search_box = object_repository.search_box_locator
        self.video_title = object_repository.video_title_locator
        self.video_locator = object_repository.video_locator
        self.wait_until = object_repository.wait_until
        self.wait_visible = object_repository.wait_visible
        self.enter_key = object_repository.enter_key

    def search(self, query: str) -> None:
        from utils.logger import FrameworkLogger

        FrameworkLogger.get_logger().info("Searching YouTube for %s", query)
        self.utils.fill(self.search_box, query, self.wait_visible)
        self.utils.press(self.search_box, self.enter_key, self.wait_visible)
        self.utils.wait_for_load(self.wait_until)

    def open_first_result(self) -> str:
        from utils.logger import FrameworkLogger

        FrameworkLogger.get_logger().info("Opening first YouTube result")
        title = self.utils.get_text(self.video_title, wait_state=self.wait_visible)
        self.utils.click(self.video_title, wait_state=self.wait_visible)
        self.utils.wait_for_url("**/watch?v=*", self.wait_until)
        return title

    def play(self) -> None:
        self.utils.wait_for_visible(self.video_locator, wait_state=self.wait_visible)
        self.utils.evaluate(f"document.querySelector('{self.video_locator}')?.play()")
