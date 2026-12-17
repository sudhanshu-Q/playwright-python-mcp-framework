from playwright.sync_api import Page

from utils.common_utils import CommonUtils


class BasePage:
    def __init__(self, page: Page, base_url: str) -> None:
        self.page = page
        self.base_url = base_url
        self.utils = CommonUtils(page)

    def open(self) -> None:
        from .object_repository import object_repository

        self.utils.navigate(self.base_url, object_repository.wait_until)
