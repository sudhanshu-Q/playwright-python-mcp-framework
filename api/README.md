# Playwright API Test Structure

```text
api/
  conftest.py              # API request and client fixtures
  config/
    api_config.properties  # API base URL and timeout
    api_settings.py        # Typed API configuration
  client/
    api_client.py          # Reusable HTTP operations
  data/
    post_payload.json      # Example request payload
  tests/
    test_posts_api.py      # API test cases
```

## Run API tests

```powershell
py -3 -m pytest api/tests -v -m api
```

Override the example API base URL and timeout:

```powershell
$env:API_BASE_URL="https://api.example.com"
$env:API_TIMEOUT_MS="30000"
py -3 -m pytest api/tests -v -m api
Remove-Item Env:API_BASE_URL
Remove-Item Env:API_TIMEOUT_MS
```
