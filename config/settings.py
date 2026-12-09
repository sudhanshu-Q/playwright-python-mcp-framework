from dataclasses import dataclass


@dataclass(frozen=True)
class TestConfig:
    base_url: str = "https://www.youtube.com"
    browser_channel: str = "chrome"
    headless: bool = False
    slow_mo: int = 1000
    default_timeout_ms: int = 20_000


config = TestConfig()
