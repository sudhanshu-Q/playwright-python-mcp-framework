# YouTube UI Test Framework

A Playwright and pytest framework for testing YouTube with Firefox, Chromium, Google Chrome, or WebKit. The framework follows Page Object Model conventions and separates framework configuration, page objects, object locators, reusable utilities, reports, screenshots, and traces.

## Framework Architecture

```text
config/
  config.properties       # Framework runtime configuration
  settings.py             # Properties loader and TestConfig dataclass
  conftest.py             # Browser, trace, and failure fixtures
  __init__.py             # Exposes shared configuration

pages/
  base_page.py            # Generic page behavior
  youtube_page.py         # YouTube-specific page actions
  object_repository.py    # YouTube URLs, locators, queries, and page constants
  __init__.py

utils/
  common_utils.py         # Reusable Playwright actions
  dashboard_utils.py      # Latest-run dashboard generation
  report_utils.py         # Report archiving and timestamp helpers
  __init__.py

dashboard_server.py       # Local dashboard web server

tests/
  test_youtube_automation.py

Generated output:
  reports/pytest/         # Current pytest HTML report
  reports/allure-<date-time>/  # Current Allure results and report
  reports/archive/        # Timestamped previous reports
  reports/dashboard/      # Latest-run dashboard
  screenshots/            # Failure screenshots
  traces/                 # Playwright trace ZIP files
```

## Responsibilities

- `config/config.properties` contains framework settings only, such as browser, timeout, screenshot directory, and tracing.
- `config/settings.py` loads properties and provides the frozen `config` object.
- `config/conftest.py` provides the `browser_page` fixture and captures screenshots and traces.
- `pages/object_repository.py` contains page-specific values, including URL, search query, locators, wait states, and URL fragments.
- `pages/base_page.py` provides common page behavior and navigation.
- `pages/youtube_page.py` performs YouTube actions through the shared repository and utility methods.
- `utils/common_utils.py` provides reusable navigation, locator, input, click, text, wait, JavaScript, and screenshot methods.
- `tests/` contains test scenarios only; browser setup and low-level Playwright implementation are kept outside test methods.

## Requirements

- Windows
- Python 3
- Playwright-supported browser: Firefox, Chromium, Google Chrome, or WebKit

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
dashboard_dir=reports/dashboard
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

Run only UI-marked tests:

```powershell
py -3 -m pytest -m ui
```

Run one browser UI test:

```powershell
py -3 -m pytest tests/test_youtube_automation.py::test_youtube_ui_in_browser -v
```

## Package and Fixture Loading

The root `conftest.py` registers the framework fixtures:

```python
pytest_plugins = ["config.conftest"]
```

The `pytest_configure` and `pytest_sessionstart` hooks create a timestamped Allure output directory and archive the previous reports. The `browser_page` fixture:

1. Creates the configured Playwright browser.
2. Creates a browser context and page.
3. Applies the default timeout.
4. Starts tracing when enabled.
5. Runs the test.
6. Stops tracing and captures failure output.
7. Closes the context and browser.

## Screenshots

Failed tests automatically create full-page screenshots in the configured `screenshot_dir`.

```properties
screenshot_dir=screenshots
```

Example output:

```text
screenshots/test_youtube_ui_in_browser.png
```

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

Open the generated trace:

```powershell
py -3 -m playwright show-trace traces/test_youtube_ui_in_browser.zip
```

Alternatively, open `https://trace.playwright.dev/` and upload the ZIP trace.

## Report Archiving

Before each pytest session, `ReportUtils.archive_previous_reports()` moves existing reports and Allure output into a timestamped folder prefixed with `allure-` under `reports/archive/`.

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
        reportYouTube.html
      allure-2026-12-17_17-10-00-123456/
        results/
        report/
  pytest/
    reportYouTube.html
  allure-2026-12-17_17-28-00-123456/
    results/
    report/
```

Both active Allure reports and archived Allure reports use the `allure-YYYY-MM-DD_HH-MM-SS-microseconds` prefix.

## Latest Report Dashboard

A standalone dashboard summarizes the latest Allure and pytest run.

```text
reports/dashboard/index.html
```

It includes:

- Total, passed, failed, skipped, broken, and unknown test counts
- Test names, suites, descriptions, tags, and durations
- Links to the latest Allure and pytest reports
- Recent Playwright trace links
- Recent failure screenshot links

`DashboardUtils.generate()` extracts test details from the latest `allure-*` results directory and pytest HTML report. The dashboard is regenerated after pytest finishes through `pytest_sessionfinish` and can also be regenerated manually.

Start a local web server:

```powershell
py -3 dashboard_server.py
```

Open:

```text
http://127.0.0.1:8000/reports/dashboard/
```

Stop the server with `Ctrl+C`. You can also open `reports/dashboard/index.html` directly, although generated links work best through the local server.

Generate the dashboard without starting the server:

```powershell
py -3 -c "from utils.dashboard_utils import DashboardUtils; print(DashboardUtils.generate('reports', 'reports/dashboard'))"
```

## HTML and Allure Reports

A pytest run generates all reports under `reports/`. A separate root-level `allure-results/` directory is not used. Allure output uses a date-and-time-prefixed folder for every run.

```text
reports/
  pytest/reportYouTube.html
  allure-2026-12-17_17-28-00-123456/
    results/            # Allure raw result files
    report/             # Generated static Allure report
```

- pytest HTML: `reports/pytest/reportYouTube.html`
- Allure results: `reports/allure-<date-time>/results/`
- Allure report: `reports/allure-<date-time>/report/`

Run with reports:

```powershell
py -3 -m pytest tests/test_youtube_automation.py --html=reports/pytest/reportYouTube.html --self-contained-html
```

The shorter command uses options from `pytest.ini`:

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
