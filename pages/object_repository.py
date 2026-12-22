from dataclasses import dataclass


@dataclass(frozen=True)
class YouTubeObjectRepository:
    base_url: str = "https://www.youtube.com"
    subscriptions_url: str = "https://www.youtube.com/feed/subscriptions"
    search_query: str = "Playwright Python"
    search_box_locator: str = "input[name='search_query']"
    video_title_locator: str = (
        "ytd-video-renderer a#video-title, "
        "ytd-rich-item-renderer a#video-title"
    )
    video_locator: str = "video"
    watch_url_fragment: str = "/watch?v="
    wait_until: str = "domcontentloaded"
    wait_visible: str = "visible"
    enter_key: str = "Enter"


object_repository = YouTubeObjectRepository()
