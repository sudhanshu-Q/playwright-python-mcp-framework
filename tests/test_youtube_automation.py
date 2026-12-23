import pytest

from pages.object_repository import object_repository
from pages.youtube_page import YouTubePage

@pytest.mark.sanity
@pytest.mark.smoke
@pytest.mark.regression
@pytest.mark.ui
def test_youtube_ui_in_browser(browser_page):
    """Search YouTube and open the first video in the configured browser."""
    youtube = YouTubePage(browser_page, object_repository.base_url)
    youtube.open()
    youtube.search(object_repository.search_query)

    title = youtube.open_first_result()

    assert title
    assert object_repository.watch_url_fragment in browser_page.url
