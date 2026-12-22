from pathlib import Path
from typing import Any

from playwright.sync_api import Locator, Page

from utils.logger import FrameworkLogger


class CommonUtils:
    """Reusable Playwright actions shared by page objects."""

    def __init__(self, page: Page) -> None:
        self.page = page

    def navigate(self, url: str, wait_until: str = "domcontentloaded") -> None:
        logger = FrameworkLogger.get_logger()
        logger.info("Navigating to %s with wait state %s", url, wait_until)
        self.page.goto(url, wait_until=wait_until)

    def locator(self, selector: str, index: int | None = None) -> Locator:
        located = self.page.locator(selector)
        return located if index is None else located.nth(index)

    def wait_for_visible(
        self, selector: str, index: int | None = None, wait_state: str = "visible"
    ) -> Locator:
        located = self.locator(selector, index)
        located.wait_for(state=wait_state)
        return located

    def fill(self, selector: str, value: str, wait_state: str = "visible") -> None:
        FrameworkLogger.get_logger().info("Filling locator %s", selector)
        located = self.wait_for_visible(selector, wait_state=wait_state)
        located.fill(value)

    def press(self, selector: str, key: str, wait_state: str = "visible") -> None:
        located = self.wait_for_visible(selector, wait_state=wait_state)
        located.press(key)

    def click(self, selector: str, index: int = 0, wait_state: str = "visible") -> None:
        FrameworkLogger.get_logger().info("Clicking locator %s", selector)
        located = self.wait_for_visible(selector, index, wait_state)
        located.click()

    def get_text(self, selector: str, index: int = 0, wait_state: str = "visible") -> str:
        located = self.wait_for_visible(selector, index, wait_state)
        return located.inner_text().strip()

    def wait_for_load(self, wait_until: str = "domcontentloaded") -> None:
        self.page.wait_for_load_state(wait_until)

    def wait_for_url(self, url_pattern: str, wait_until: str = "domcontentloaded") -> None:
        self.page.wait_for_url(url_pattern, wait_until=wait_until)

    def evaluate(self, expression: str) -> Any:
        return self.page.evaluate(expression)

    def screenshot(self, directory: str | Path, file_name: str) -> str:
        screenshot_dir = Path(directory)
        screenshot_dir.mkdir(parents=True, exist_ok=True)
        screenshot_path = screenshot_dir / file_name
        self.page.screenshot(path=str(screenshot_path), full_page=True)
        FrameworkLogger.get_logger().info("Screenshot saved to %s", screenshot_path)
        return str(screenshot_path)

    def screenshot_element(
        self, element: Locator, directory: str | Path, file_name: str
    ) -> str:
        screenshot_dir = Path(directory)
        screenshot_dir.mkdir(parents=True, exist_ok=True)
        screenshot_path = screenshot_dir / file_name
        element.screenshot(path=str(screenshot_path))
        FrameworkLogger.get_logger().info(
            "Element screenshot saved to %s", screenshot_path
        )
        return str(screenshot_path)
