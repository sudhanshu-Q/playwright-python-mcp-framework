import pytest

from pages.object_repository import object_repository
from pages.youtube_subscription_page import YouTubeSubscriptionPage

@pytest.mark.sanity
@pytest.mark.ui
def test_youtube_ui_subscription(browser_page):
    """Verify the YouTube Subscriptions page in the selected browser."""
    subscriptions = YouTubeSubscriptionPage(
        browser_page,
        object_repository.subscriptions_url,
    )

    subscriptions.open_subscriptions()

    assert subscriptions.is_subscriptions_page()
