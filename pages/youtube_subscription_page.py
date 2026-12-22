from playwright.sync_api import Page

from utils.logger import FrameworkLogger
from .base_page import BasePage
from .object_repository import object_repository


class YouTubeSubscriptionPage(BasePage):
    """Page object for the YouTube Subscriptions feed."""

    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)
        self.subscriptions_url_fragment = "/feed/subscriptions"

    def open_subscriptions(self) -> None:
        FrameworkLogger.get_logger().info(
            "Opening YouTube Subscriptions page: %s",
            object_repository.subscriptions_url,
        )
        self.utils.navigate(
            object_repository.subscriptions_url,
            object_repository.wait_until,
        )

    def is_subscriptions_page(self) -> bool:
        self.utils.wait_for_load(object_repository.wait_until)
        return self.subscriptions_url_fragment in self.page.url
