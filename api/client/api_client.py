from typing import Any

from playwright.sync_api import APIRequestContext, APIResponse


class ApiClient:
    """Reusable Playwright API request wrapper."""

    def __init__(self, request: APIRequestContext) -> None:
        self.request = request

    def get(self, path: str, params: dict[str, Any] | None = None) -> APIResponse:
        return self.request.get(path, params=params)

    def post(self, path: str, data: dict[str, Any] | None = None) -> APIResponse:
        return self.request.post(path, data=data)

    def put(self, path: str, data: dict[str, Any] | None = None) -> APIResponse:
        return self.request.put(path, data=data)

    def patch(self, path: str, data: dict[str, Any] | None = None) -> APIResponse:
        return self.request.patch(path, data=data)

    def delete(self, path: str) -> APIResponse:
        return self.request.delete(path)

    @staticmethod
    def validate_status(response: APIResponse, expected_status: int = 200) -> None:
        if response.status != expected_status:
            raise AssertionError(
                f"Expected HTTP {expected_status}, received HTTP {response.status}: "
                f"{response.text()}"
            )
