from playwright.sync_api import Page

from .base_page import BasePage


class YouTubePage(BasePage):
    SEARCH_BOX = "input[name='search_query']"
    VIDEO_TITLE = "ytd-video-renderer a#video-title, ytd-rich-item-renderer a#video-title"

    def search(self, query: str) -> None:
        search_box = self.page.locator(self.SEARCH_BOX)
        search_box.wait_for(state="visible")
        search_box.fill(query)
        search_box.press("Enter")
        self.page.wait_for_load_state("domcontentloaded")

    def open_first_result(self) -> str:
        first_video = self.page.locator(self.VIDEO_TITLE).first
        first_video.wait_for(state="visible")
        title = first_video.inner_text().strip()
        first_video.click()
        self.page.wait_for_load_state("domcontentloaded")
        return title

    def play(self) -> None:
        self.page.locator("video").first.wait_for(state="visible")
        self.page.evaluate("document.querySelector('video')?.play()")
