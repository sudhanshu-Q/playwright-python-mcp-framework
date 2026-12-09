# YouTube UI Test Framework

A Playwright and pytest framework for testing YouTube in Google Chrome. It follows the Page Object Model and includes centralized configuration, reusable browser fixtures, UI test data, HTML reports, and failure screenshots.

## Framework Architecture

```text
config/
  settings.py               # Browser, URL, timeout, and speed configuration
  conftest.py               # Browser fixture and failure screenshot hook
  __init__.py               # Exposes shared configuration
conftest.py                 # Registers config/conftest.py with pytest
pages/
  base_page.py              # Shared page behavior
  youtube_page.py           # YouTube locators and UI actions
tests/
  test_youtube_automation.py
pytest.ini                  # Test discovery, UI marker, and report settings
reports/
  pytest/                   # pytest HTML report
  allure/results/           # Allure raw result files
  allure/report/            # Generated static Allure report
screenshots/                # Failure screenshots
```

### Component Overview

- **`config/settings.py`** defines shared values such as YouTube URL, Chrome channel, headless mode, slow-motion speed, and default timeout.
- **`config/conftest.py`** contains reusable pytest configuration, including the `browser_page` fixture and failure screenshot hook. It starts Chrome before each test, closes it afterward, and captures a full-page screenshot when a test fails.
- **Root `conftest.py`** registers `config.conftest` with pytest. This keeps framework fixtures available to test modules in `tests/`.
- **`BasePage`** provides common browser behavior, including navigation.
- **`YouTubePage`** contains YouTube-specific locators and page actions.
- **Test files** describe scenarios and assertions; they do not contain browser setup or low-level locator logic.
- **`pytest.ini`** discovers tests under `tests/` and generates pytest HTML and Allure reports.

## Understanding `self`

`self` is a reference to the current object instance created from a class. It provides access to attributes and methods stored on that instance.

For example:

```python
class YouTubePage(BasePage):
    SEARCH_BOX = "input[name='search_query']"

    def search(self, query: str) -> None:
        search_box = self.page.locator(self.SEARCH_BOX)
```

- `self.page` is the Playwright page assigned to this `YouTubePage` instance.
- `self.SEARCH_BOX` is the class locator used to find the YouTube search field.
- `query` is the search text supplied by the caller.

Python passes the object automatically as `self`; callers do not pass it explicitly:

```python
youtube = YouTubePage(browser_page, config.base_url)
youtube.search("Python Playwright")
```

## Requirements

- Windows
- Python 3
- Google Chrome

## Setup

```powershell
cd C:\frameworks\playwright-python-mcp-framework
py -3 -m pip install -r requirements.txt
py -3 -m playwright install chromium
```

## Run the Tests

Run the complete test suite:

```powershell
py -3 -m pytest
```

Run only UI-marked tests:

```powershell
py -3 -m pytest -m ui
```

Run only the live Chrome UI test:

```powershell
py -3 -m pytest tests/test_youtube_automation.py::test_youtube_ui_in_chrome -v
```

## Package and Fixture Loading

Pytest loads framework fixtures through the root plugin registration:

```python
pytest_plugins = ["config.conftest"]
```

The package keeps reusable browser setup and configuration logic in `config/`. The root file is only a lightweight entry point that registers those fixtures for the test suite.

## Test Flow

1. pytest discovers tests from `tests/`.
2. The `browser_page` fixture launches the configured Chrome browser.
3. The test creates a `YouTubePage` page object.
4. Page object methods perform visible UI actions.
5. The test asserts the returned title and resulting browser URL.
6. Chrome and its context close after the test.
7. pytest writes Allure result files; failures also create screenshots.

## HTML and Allure Reports

A pytest run generates both report formats under the dedicated `reports/` directory:

- pytest HTML: `reports/pytest/reportYouTube.html`
- Allure results: `reports/allure/results/`
- Allure static report: `reports/allure/report/`

Run the YouTube UI test with both reports:

```powershell
py -3 -m pytest tests/test_youtube_automation.py --html=reports/pytest/reportYouTube.html --self-contained-html --alluredir=reports/allure/results --clean-alluredir
```

The HTML report can be opened directly in a browser. Because the same reporting options are configured in `pytest.ini`, the shorter command also generates both reports:

```powershell
py -3 -m pytest tests/test_youtube_automation.py
```

Serve the Allure report with the Allure CLI:

```powershell
allure serve reports/allure/results
```

Or generate a static report:

```powershell
allure generate reports/allure/results -o reports/allure/report --clean
```

## Page Object Usage

```python
from config.settings import config
from pages.youtube_page import YouTubePage

youtube = YouTubePage(browser_page, config.base_url)
youtube.open()
youtube.search("Python Playwright")
title = youtube.open_first_result()
```
