import pytest
from playwright.sync_api import sync_playwright

from api.client.api_client import ApiClient
from api.config.api_settings import api_config


@pytest.fixture(scope="session")
def api_request_context():
    with sync_playwright() as playwright:
        context = playwright.request.new_context(
            base_url=api_config.base_url,
            extra_http_headers={"Accept": "application/json"},
            timeout=api_config.timeout_ms,
        )
        try:
            yield context
        finally:
            context.dispose()


@pytest.fixture
def api_client(api_request_context):
    return ApiClient(api_request_context)
