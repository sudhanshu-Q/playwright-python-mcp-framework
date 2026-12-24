# YouTube UI Test Framework

A Playwright and pytest framework for testing YouTube with Firefox, Chromium, Google Chrome, or WebKit. The framework follows Page Object Model conventions and separates framework configuration, page objects, object locators, reusable utilities, reports, screenshots, and traces.

## Framework Architecture

```text
config/
  config.properties       # Framework runtime configuration
  log.properties          # Logging runtime configuration
  settings.py             # Properties loader and TestConfig dataclass
  conftest.py             # Browser, trace, and failure fixtures
  __init__.py             # Exposes shared configuration

pages/
  base_page.py            # Generic page behavior
  youtube_page.py         # YouTube search and video page actions
  youtube_subscription_page.py # YouTube Subscriptions feed page actions
  object_repository.py    # YouTube URLs, locators, queries, and page constants
  __init__.py

utils/
  common_utils.py         # Reusable Playwright actions
  dashboard_utils.py      # Latest-run dashboard generation
  dashboard_runner.py     # Dashboard-triggered pytest runner
  report_utils.py         # Report archiving and timestamp helpers
  __init__.py

dashboardView/
  __init__.py
  dashboard_server.py     # Local dashboard web server
  test_dashboard_runner.py # Dashboard controls tests
  dashboard/              # Generated dashboard page

api/
  conftest.py             # Playwright API request fixture
  config/                 # API URL and timeout settings
  client/                 # Reusable API client
  data/                   # Request payload and test data
  tests/                  # API test cases

resources/
  dashboard.properties    # Dashboard host, port, and URL path
  dashboard_resource.py   # Dashboard resource loader

tests/
  test_youtube_automation.py
  test_youtube_ui_subscription.py

Generated output:
  reports/pytest/         # Current pytest HTML report
  reports/allure-<date-time>/  # Current Allure results and report
  reports/archive/        # Timestamped previous reports
  screenshots/            # Failure screenshots
  traces/                 # Playwright trace ZIP files
  logs/                   # Timestamped test-case log files
```

## Responsibilities

- `config/config.properties` contains framework settings only, such as browser, timeout, screenshot directory, and tracing.
- `config/log.properties` contains logging settings only, such as log directory, level, and console output.
- `config/settings.py` loads properties and provides the frozen `config` object.
- `config/conftest.py` provides the `browser_page` fixture and captures screenshots and traces.
- `pages/object_repository.py` contains page-specific values, including URL, search query, locators, wait states, and URL fragments.
- `pages/base_page.py` provides common page behavior and navigation.
- `pages/youtube_page.py` performs YouTube search and video actions through the shared repository and utility methods.
- `pages/youtube_subscription_page.py` provides the YouTube Subscriptions feed page actions.
- `utils/common_utils.py` provides reusable navigation, locator, input, click, text, wait, JavaScript, and screenshot methods.
- `utils/logger.py` provides centralized console and file logging.
- `api/` contains Playwright API fixtures, reusable API client methods, test data, configuration, and API test cases.
- `dashboardView/` contains the local dashboard server, generated dashboard page, and dashboard-control tests.
- `tests/` contains test scenarios only; browser setup and low-level Playwright implementation are kept outside test methods.

## Logging

Logging uses Python's standard `logging` module and is configured separately in `config/log.properties`:

```properties
log_dir=logs
log_level=INFO
log_to_console=true
```

Supported levels include `DEBUG`, `INFO`, `WARNING`, `ERROR`, and `CRITICAL`. Each pytest test creates a timestamped log file named with the testcase name, such as:

```text
logs/test_youtube_ui_in_browser-2026-12-21_12-53-37.log
```

Parameterized testcase names are sanitized so brackets and invalid filename characters are replaced with hyphens.
Use `FrameworkLogger` in custom code:

```python
from utils.logger import FrameworkLogger

logger = FrameworkLogger.get_logger()
logger.info("Starting custom operation")
logger.debug("Locator: %s", "input[name='search_query']")
logger.error("Operation failed")
```

Browser launches, navigation, searches, clicks, screenshots, pytest session lifecycle, and failures are logged automatically through the fixtures and common utilities.

Set `log_to_console=false` to write only to files. Access parsed logging settings with `log_config`:

```python
from config.settings import log_config

print(log_config.log_dir)
print(log_config.log_level)
```

## Requirements

- Windows
- Python 3
- Playwright-supported browser: Firefox, Chromium, Google Chrome, or WebKit
- pytest-xdist for parallel test execution

## Setup

```powershell
cd C:\frameworks\playwright-python-mcp-framework
py -3 -m pip install -r requirements.txt
py -3 -m playwright install firefox
py -3 -m playwright install chromium
```

Use `py -3 -m playwright install` to install all supported Playwright browsers.

## Framework Properties

Configure framework values in `config/config.properties`:

```properties
browser_name=firefox
browser_channel=
headless=false
slow_mo=1000
default_timeout_ms=20000
screenshot_dir=screenshots
trace_dir=traces
trace_enabled=true
trace_mode=retain-on-failure
report_dir=reports
archive_dir=reports/archive
dashboard_dir=dashboardView/dashboard
supported_browsers=chromium,firefox,webkit
```

### Browser Settings

- `browser_name`: `chromium`, `firefox`, or `webkit`
- `browser_channel`: optional browser channel such as `chrome`
- `headless`: `true` or `false`
- `slow_mo`: Playwright slow-motion delay in milliseconds
- `default_timeout_ms`: default operation timeout in milliseconds
- `supported_browsers`: list used for browser validation
- `report_dir`: active report output directory
- `archive_dir`: location for previous reports
- `dashboard_dir`: latest dashboard output directory

For Google Chrome, use:

```properties
browser_name=chromium
browser_channel=chrome
```

For bundled Chromium, Firefox, or WebKit, leave `browser_channel` empty:

```properties
browser_name=firefox
browser_channel=
```

The `PropertiesConfig` class in `config/settings.py` reads, validates, and converts properties. Access the resulting configuration with:

```python
from config.settings import config

print(config.browser_name)
print(config.headless)
```

## Object Repository

Page-specific values belong in `pages/object_repository.py`, not in `config.properties`.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class YouTubeObjectRepository:
    base_url: str = "https://www.youtube.com"
    search_query: str = "Playwright Python"
    search_box_locator: str = "input[name='search_query']"
    video_title_locator: str = "ytd-video-renderer a#video-title"
    video_locator: str = "video"
    watch_url_fragment: str = "/watch?v="
    wait_until: str = "domcontentloaded"
    wait_visible: str = "visible"
    enter_key: str = "Enter"

object_repository = YouTubeObjectRepository()
```

Import the repository where page or test values are required:

```python
from pages.object_repository import object_repository

base_url = object_repository.base_url
search_query = object_repository.search_query
```

## Common Utilities

`utils/common_utils.py` provides generic reusable Playwright operations:

- `navigate()`
- `locator()`
- `wait_for_visible()`
- `fill()`
- `press()`
- `click()`
- `get_text()`
- `wait_for_load()`
- `wait_for_url()`
- `evaluate()`
- `screenshot()`
- `screenshot_element()`

The `browser_page` fixture automatically saves a full-page screenshot when a test
fails. To capture a particular element, pass its Playwright `Locator` to
`screenshot_element()`:

```python
import pytest

from utils.common_utils import CommonUtils


@pytest.mark.ui
def test_example(browser_page):
    element = browser_page.locator("h1")
    element.wait_for(state="visible")

    element_screenshot = CommonUtils(browser_page).screenshot_element(
        element,
        "screenshots",
        "failed-heading.png",
    )
    assert element_screenshot
```

The method creates the screenshot directory if needed and returns the saved file
path. Call it for the element you want to inspect; element screenshots are not
selected automatically from a failed assertion.

`BasePage` exposes these utilities as `self.utils`:

```python
class BasePage:
    def __init__(self, page, base_url):
        self.page = page
        self.base_url = base_url
        self.utils = CommonUtils(page)
```

Page actions should use `CommonUtils` instead of calling low-level Playwright APIs directly:

```python
youtube.search("Python Playwright")
first_title = youtube.open_first_result()
```

## Page Object Usage

```python
from pages.object_repository import object_repository
from pages.youtube_page import YouTubePage


youtube = YouTubePage(browser_page, object_repository.base_url)
youtube.open()
youtube.search(object_repository.search_query)
title = youtube.open_first_result()
```

The test should assert behavior without duplicating browser setup or locator definitions:

```python
assert title
assert object_repository.watch_url_fragment in browser_page.url
```

## Running Tests

Run the complete suite:

```powershell
py -3 -m pytest
```

Pytest discovers UI tests in `tests/`, API tests in `api/tests/`, and dashboard-control tests in `dashboardView/`.

### Smoke, Sanity, and Regression Suites

Tests can belong to multiple suites by combining pytest markers:

```python
@pytest.mark.smoke
@pytest.mark.ui
def test_critical_ui_flow(browser_page):
    ...

@pytest.mark.sanity
@pytest.mark.api
def test_critical_api(api_client):
    ...

@pytest.mark.regression
@pytest.mark.ui
def test_full_ui_flow(browser_page):
    ...
```

The suite markers are registered in `pytest.ini`:

```ini
[pytest]
markers =
    smoke: Fast smoke tests
    sanity: High-priority sanity tests
    regression: Complete regression tests
    ui: Browser UI tests
    api: API tests
```

Run a suite by marker:

```powershell
py -3 -m pytest -m smoke
py -3 -m pytest -m sanity
py -3 -m pytest -m regression
```

Combine suites or exclude a suite with pytest expressions:

```powershell
py -3 -m pytest -m "smoke or sanity"
py -3 -m pytest -m "api and regression"
py -3 -m pytest -m "not regression"
```

Run a suite with reports and Allure results:

```powershell
py -3 -m pytest -m smoke --html=reports/pytest/smoke-suite.html --self-contained-html
```

Suite marker assignments:

- `test_get_post`: smoke, sanity, and regression API coverage
- `test_create_post`: sanity API coverage
- `test_youtube_ui_in_browser`: smoke, sanity, and regression UI coverage
- `test_youtube_ui_subscription`: sanity UI coverage

### Automatic Retries

All pytest suites use `pytest-rerunfailures` with a maximum of three reruns and a two-second delay:

```ini
addopts = -v --tb=short -n 2 --reruns 3 --reruns-delay 2 --self-contained-html
```

Install the dependency from `requirements.txt`. A test receives at most four executions: the initial run plus three retries. Override retry behavior for a local command if needed:

```powershell
py -3 -m pytest --reruns 1 --reruns-delay 1
```

### Run Tests in GitHub Actions

The workflow in `.github/workflows/test.yml` runs smoke, sanity, and regression jobs on GitHub-hosted Ubuntu runners only when code is pushed to `main`, including merges, and through manual workflow dispatch. It installs Python dependencies and Chromium/Firefox, enables headless mode, generates traces, and uploads reports and logs as workflow artifacts.

```yaml
# .github/workflows/test.yml
name: Playwright Tests
on:
  push:
    branches:
      - main
  workflow_dispatch:
```

Each suite is executed with its pytest marker:

```powershell
python -m pytest -m smoke
python -m pytest -m sanity
python -m pytest -m regression
```

The workflow does not run while a pull request is open. After the pull request is merged into `main`, GitHub triggers the push event automatically. To run manually, open **Actions** → **Playwright Tests** → **Run workflow**.

Failed tests are rerun automatically up to three retries by `pytest-rerunfailures`. Each rerun waits two seconds before starting again. The pytest HTML and JUnit reports contain the final rerun result. A test that passes on a retry is not reported as a failure, while a test that still fails after all retries fails the workflow.

Before each suite starts, GitHub Actions removes previous reports, traces, screenshots, and logs. The matching `smoke-latest-test-artifacts`, `sanity-latest-test-artifacts`, or `regression-latest-test-artifacts` artifact uploads only the latest run's reports, Allure raw results, traces, screenshots, and logs.

GitHub Actions uses these environment overrides:

```text
PLAYWRIGHT_HEADLESS=true
PLAYWRIGHT_TEST_BROWSER=chromium or firefox
PLAYWRIGHT_TRACE_ENABLED=true
PLAYWRIGHT_TRACE_MODE=on
```

Run only API tests:

```powershell
py -3 -m pytest api/tests -v -m api
```

Run only the dashboard-control tests:

```powershell
py -3 -m pytest dashboardView/test_dashboard_runner.py -v
```

Run only UI-marked tests:

```powershell
py -3 -m pytest -m ui
```

Run one browser UI test:

```powershell
py -3 -m pytest tests/test_youtube_automation.py::test_youtube_ui_in_browser -v
```

Run the YouTube Subscriptions test with the configured browser:

```powershell
py -3 -m pytest tests/test_youtube_ui_subscription.py -v
```

The framework's `browser_page` fixture uses the selected browser to launch the matching Playwright browser.

This generates the pytest HTML report and timestamped Allure raw results automatically:

```powershell
py -3 -m pytest tests/test_youtube_ui_subscription.py --html=reports/pytest/test_youtube_ui_subscription.html --self-contained-html
```

To run the complete suite and generate an individual trace for every test, use the PowerShell command documented in [Playwright Trace Viewer](#playwright-trace-viewer).

Each test saves its trace under `traces/` using the pytest test name, for example:

```text
traces/test_youtube_ui_in_browser.zip
traces/test_youtube_ui_subscription.zip
```

If `pytest_configure` redirects Allure output to a timestamped folder, serve the latest Allure results with:

```powershell
$latest = Get-ChildItem reports -Directory -Filter "allure-*" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
allure serve "$($latest.FullName)/results"
```

## Package and Fixture Loading

The root `conftest.py` registers the framework fixtures:

```python
pytest_plugins = ["config.conftest"]
```

The `pytest_configure` and `pytest_sessionstart` hooks create a timestamped Allure output directory and archive the previous reports. The `browser_name` fixture selects the browser, while `browser_page` launches it:

1. Selects the browser from the dashboard or the configured default.
2. Creates the selected Playwright browser.
3. Creates a browser context and page.
4. Applies the default timeout.
5. Starts tracing when enabled.
6. Runs the test.
7. Stops tracing and captures failure output.
8. Closes the context and browser.

## Screenshots

The pytest failure listener automatically attaches the failure error and, for UI tests, a full-page screenshot to pytest HTML and Allure reports. API and other non-browser failures receive the error text even when no screenshot is available.

Failed UI tests automatically create full-page screenshots in the configured `screenshot_dir`.

```properties
screenshot_dir=screenshots
```

Example output:

```text
screenshots/test_youtube_ui_in_browser.png
```

The listener attaches these artifacts by test name:

- pytest HTML: `Failure Error` and `Failure Screenshot` extras under the failed test
- Allure: `Failure Error` text and `Failure Screenshot` PNG attachments under the failed test
- Screenshots: full-page PNG files in `screenshots/<test-name>.png`
- Logs: framework and pytest output remain available under `logs/`

Open the pytest report from `reports/pytest/`. Its filename is the testcase name for a specific node, the suite name for a suite run, or `all-tests.html` for a full UI/API run. Open the latest static Allure report from `reports/allure-<date-time>/report/index.html`, or serve the latest raw results with `allure serve "reports/allure-<date-time>/results"`.

## Playwright Trace Viewer

Tracing is configured in `config/config.properties`:

```properties
trace_enabled=true
trace_mode=retain-on-failure
trace_dir=traces
```

Supported modes:

- `on`: save a trace for every test
- `retain-on-failure`: save traces only for failed tests
- `trace_enabled=false`: disable tracing

The fixture records screenshots, snapshots, and source code. Run a test:

```powershell
py -3 -m pytest tests/test_youtube_automation.py -v
```

To run the full suite and save one trace per test name:

```powershell
$env:PLAYWRIGHT_TRACE_ENABLED="true"
$env:PLAYWRIGHT_TRACE_MODE="on"
py -3 -m pytest
Remove-Item Env:PLAYWRIGHT_TRACE_ENABLED
Remove-Item Env:PLAYWRIGHT_TRACE_MODE
```

Dashboard **Run all tests** automatically uses the same per-test trace behavior. Trace names are derived from `request.node.name`, such as `traces/test_youtube_ui_in_browser.zip`.

Open the generated trace:

```powershell
py -3 -m playwright show-trace traces/test_youtube_ui_in_browser.zip
```

Alternatively, open `https://trace.playwright.dev/` and upload the ZIP trace.

## Report Archiving

Before each pytest session, `ReportUtils.archive_previous_reports()` moves previous reports and Allure output into a timestamped folder prefixed with `allure-` under `reports/archive/`. The latest dashboard stays in place so its run controls remain available while tests are executing.

```properties
report_dir=reports
archive_dir=reports/archive
```

Example structure:

```text
reports/
  archive/
    allure-2026-12-17_17-20-00-123456/
      pytest/
        test_youtube_ui_subscription.html
      allure-2026-12-17_17-10-00-123456/
        results/
        report/
  pytest/
    test_youtube_ui_subscription.html
  allure-2026-12-17_17-28-00-123456/
    results/
    report/
```

Both active Allure reports and archived Allure reports use the `allure-YYYY-MM-DD_HH-MM-SS-microseconds` prefix.

## Latest Report Dashboard

A standalone dashboard summarizes the latest Allure and pytest run.

```text
dashboardView/dashboard/index.html
```

The dashboard file is generated under `dashboardView/dashboard/`; its browser URL remains configured separately as `/reports/dashboard/`.

It includes:

- Total, passed, failed, skipped, broken, and unknown test counts
- Test names, suites, descriptions, tags, and durations
- Links to the latest Allure and pytest reports
- Browser dropdown and a separate **Run all tests** section
- A discoverable UI/API test inventory with an individual **Run test** button per testcase
- Per-test pytest and Allure report links, trace viewer actions, logs, and failure screenshots
- Local Playwright Trace Viewer launch buttons
- Recent logs, trace ZIPs, and failure screenshots

`DashboardUtils.generate()` extracts test details from the latest `allure-*` results directory and pytest HTML report. The dashboard is regenerated after pytest finishes through `pytest_sessionfinish` and can also be regenerated manually.

Choose Chromium, Firefox, or WebKit and select **Run all tests** to run all UI tests under `tests/` and API tests under `api/tests/`. Use **Run test** beside any inventory entry to run only that pytest node ID. Dashboard runs automatically enable tracing and save one ZIP trace per test name under `traces/`. The dashboard shows the run status and links to the pytest report, generated Allure report, run log, trace viewer, and failure screenshot. If the Allure CLI is available on `PATH`, the dashboard generates the static Allure HTML report after the tests finish.

Select **Open trace viewer** beside a trace to launch Playwright's local trace viewer on this computer. The dashboard server binds to a loopback address and only serves reports, traces, logs, screenshots, and its own run endpoints; do not expose it to a network.

Dashboard server values are stored in `resources/dashboard.properties`:

```properties
dashboard_host=127.0.0.1
dashboard_port=8000
dashboard_url_path=/reports/dashboard/
```

`DashboardResource.load()` validates and loads these reusable values for `dashboardView.dashboard_server`.

Start a local web server:

```powershell
py -3 -m dashboardView.dashboard_server
```

Open:

```text
http://127.0.0.1:8000/reports/dashboard/
```

Stop the server with `Ctrl+C`. Interactive test controls, report links, and trace viewer buttons require the local server.

Generate the dashboard without starting the server:

```powershell
py -3 -c "from utils.dashboard_utils import DashboardUtils; print(DashboardUtils.generate('reports', 'dashboardView/dashboard'))"
```

## HTML and Allure Reports

Pytest HTML and Allure reports are generated under `reports/`; the dashboard page is generated at `dashboardView/dashboard/index.html`. A separate root-level `allure-results/` directory is not used. Allure output uses a date-and-time-prefixed folder for every run.

```text
reports/
  pytest/test_youtube_ui_subscription.html
  allure-2026-12-17_17-28-00-123456/
    results/            # Allure raw result files
    report/             # Generated static Allure report
```

- pytest HTML: `reports/pytest/<testcase-or-suite-name>.html`
- Allure results: `reports/allure-<date-time>/results/`
- Allure report: `reports/allure-<date-time>/report/`

Run with reports:

```powershell
py -3 -m pytest tests/test_youtube_automation.py --html=reports/pytest/test_youtube_ui_in_browser.html --self-contained-html
```

## Release Notes

Release changes are tracked in `CHANGELOG.md`. Create a semantic version tag after merging tested changes into `main`:

```powershell
git tag -a v1.0.0 -m "Release v1.0.0"
git push origin v1.0.0
```

The `.github/workflows/release.yml` workflow creates the GitHub release and generated commit/PR notes automatically. Update `CHANGELOG.md` before tagging to describe added features, changes, fixes, testing, and known limitations.

The shorter command uses options from `pytest.ini`, including `-n 2` for parallel execution:

```powershell
py -3 -m pytest tests/test_youtube_automation.py
```

Serve Allure interactively:

```powershell
allure serve "reports/allure-<date-time>/results"
```

Generate a static Allure report:

```powershell
allure generate "reports/allure-<date-time>/results" -o "reports/allure-<date-time>/report" --clean
```
