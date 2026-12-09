from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from config.settings import config


@pytest.fixture
def browser_page(request):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=config.headless,
            channel=config.browser_channel,
            slow_mo=config.slow_mo,
        )
        context = browser.new_context()
        page = context.new_page()
        page.set_default_timeout(config.default_timeout_ms)

        yield page

        if hasattr(request.node, "rep_call") and request.node.rep_call.failed:
            screenshot_dir = Path("screenshots")
            screenshot_dir.mkdir(exist_ok=True)
            page.screenshot(
                path=str(screenshot_dir / f"{request.node.name}.png"),
                full_page=True,
            )

        context.close()
        browser.close()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)
