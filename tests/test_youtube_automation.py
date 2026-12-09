import pytest

from config.settings import config
from pages.youtube_page import YouTubePage


@pytest.mark.ui
def test_youtube_ui_in_chrome(browser_page):
    """Search YouTube and open the first video in Chrome."""
    youtube = YouTubePage(browser_page, config.base_url)
    youtube.open()
    youtube.search("Playwright Python")

    title = youtube.open_first_result()

    assert title
    assert "/watch?v=" in browser_page.url
