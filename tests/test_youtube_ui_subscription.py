import pytest

from pages.object_repository import object_repository
from pages.youtube_subscription_page import YouTubeSubscriptionPage


@pytest.mark.ui
@pytest.mark.parametrize(
    "browser_name",
    ["chromium", "firefox"],
)
def test_youtube_ui_subscription(browser_page, browser_name):
    """Verify the YouTube Subscriptions page in parallel browsers."""
    subscriptions = YouTubeSubscriptionPage(
        browser_page,
        object_repository.subscriptions_url,
    )

    subscriptions.open_subscriptions()

    assert subscriptions.is_subscriptions_page()
