from pathlib import Path
import os
import re

import allure
import pytest
from pytest_html import extras
from playwright.sync_api import sync_playwright
from config.settings import config as framework_config, log_config
from utils.common_utils import CommonUtils
from utils.dashboard_utils import DashboardUtils
from utils.report_utils import ReportUtils
from utils.logger import FrameworkLogger


ALLURE_RESULTS_DIR: Path | None = None
ALLURE_REPORT_DIR: Path | None = None
ALLURE_TIMESTAMP: str | None = None


def get_report_name(config) -> str:
    explicit_name = os.environ.get("PYTEST_HTML_REPORT_NAME")
    if explicit_name:
        report_name = explicit_name
    else:
        node_ids = [arg for arg in getattr(config, "args", []) if "::" in arg]
        if len(node_ids) == 1:
            report_name = node_ids[0].rsplit("::", 1)[1]
        else:
            suite = os.environ.get("PYTEST_SUITE")
            report_name = f"{suite}-suite" if suite else "all-tests"

    report_name = re.sub(
        r"[^A-Za-z0-9_.-]+", "-", report_name
    ).strip("-." ) or "test-report"
    if not report_name.endswith(".html"):
        report_name = f"{report_name}.html"
    return report_name


def get_trace_mode() -> str:
    """Resolve the trace mode from an environment override or framework config."""
    trace_mode = os.environ.get("PLAYWRIGHT_TRACE_MODE")
    trace_mode = (trace_mode or framework_config.trace_mode).lower()
    if trace_mode not in {"on", "retain-on-failure"}:
        raise ValueError("trace_mode must be 'on' or 'retain-on-failure'")
    return trace_mode


def get_trace_path(test_name: str) -> Path:
    """Build the individual trace path for a pytest test name."""
    trace_dir = Path(framework_config.trace_dir)
    trace_dir.mkdir(parents=True, exist_ok=True)
    return trace_dir / f"{test_name}.zip"


def pytest_configure(config):
    global ALLURE_RESULTS_DIR, ALLURE_REPORT_DIR, ALLURE_TIMESTAMP

    FrameworkLogger.configure(
        log_config.log_dir,
        log_config.log_level,
        log_config.log_to_console,
    )

    ALLURE_TIMESTAMP = os.environ.get("ALLURE_RUN_TIMESTAMP")
    if not ALLURE_TIMESTAMP:
        ALLURE_TIMESTAMP = ReportUtils.create_timestamp()
        os.environ["ALLURE_RUN_TIMESTAMP"] = ALLURE_TIMESTAMP
    allure_root = Path(framework_config.report_dir) / f"allure-{ALLURE_TIMESTAMP}"
    ALLURE_RESULTS_DIR = allure_root / "results"
    ALLURE_REPORT_DIR = allure_root / "report"

    if hasattr(config.option, "htmlpath"):
        html_report_dir = Path(framework_config.report_dir) / "pytest"
        html_report_dir.mkdir(parents=True, exist_ok=True)
        config.option.htmlpath = str(html_report_dir / get_report_name(config))

    if hasattr(config.option, "allure_report_dir"):
        config.option.allure_report_dir = str(ALLURE_RESULTS_DIR)
    if hasattr(config.option, "clean_alluredir"):
        config.option.clean_alluredir = True


def pytest_sessionstart(session):
    FrameworkLogger.get_logger().info("Starting pytest session")
    allure_relative = f"allure-{ALLURE_TIMESTAMP}"
    try:
        preserved_dashboard = (
            Path(framework_config.dashboard_dir)
            .resolve()
            .relative_to(Path(framework_config.report_dir).resolve())
            .as_posix(),
        )
    except ValueError:
        preserved_dashboard = ()

    ReportUtils.archive_previous_reports(
        framework_config.report_dir,
        framework_config.archive_dir,
        (
            "pytest",
            f"{allure_relative}/results",
            f"{allure_relative}/report",
        ),
        preserved_dirs=preserved_dashboard,
    )


def pytest_sessionfinish(session, exitstatus):
    FrameworkLogger.get_logger().info("Finished pytest session with exit status %s", exitstatus)
    DashboardUtils.generate(
        framework_config.report_dir,
        framework_config.dashboard_dir,
        framework_config.supported_browsers,
        framework_config.browser_name,
    )


@pytest.fixture
def browser_name(request):
    selected_browser = os.environ.get("PLAYWRIGHT_TEST_BROWSER")
    if selected_browser:
        if selected_browser not in framework_config.supported_browsers:
            raise ValueError(
                f"Unsupported PLAYWRIGHT_TEST_BROWSER '{selected_browser}'. "
                f"Use: {', '.join(framework_config.supported_browsers)}."
            )
        return selected_browser
    return getattr(request, "param", framework_config.browser_name)


@pytest.fixture
def browser_page(request, browser_name):
    selected_browser = browser_name

    with sync_playwright() as playwright:
        browser_type = getattr(playwright, selected_browser, None)
        if browser_type is None:
            raise ValueError(
                f"Unsupported browser_name '{selected_browser}'. "
                f"Use: {', '.join(framework_config.supported_browsers)}."
            )

        launch_options = {
            "headless": framework_config.headless,
            "slow_mo": framework_config.slow_mo,
        }
        if selected_browser == "chromium" and framework_config.browser_channel:
            launch_options["channel"] = framework_config.browser_channel

        FrameworkLogger.get_logger().info(
            "Launching browser %s", selected_browser
        )
        browser = browser_type.launch(**launch_options)
        context = browser.new_context()
        page = context.new_page()
        page.set_default_timeout(framework_config.default_timeout_ms)

        trace_enabled = os.environ.get("PLAYWRIGHT_TRACE_ENABLED")
        trace_enabled = (
            trace_enabled.lower() == "true"
            if trace_enabled is not None
            else framework_config.trace_enabled
        )
        trace_mode = get_trace_mode() if trace_enabled else framework_config.trace_mode

        if trace_enabled:
            context.tracing.start(screenshots=True, snapshots=True, sources=True)

        yield page

        test_failed = hasattr(request.node, "rep_call") and request.node.rep_call.failed
        FrameworkLogger.get_logger().info(
            "Test %s failed=%s", request.node.name, test_failed
        )

        if trace_enabled:
            trace_path = get_trace_path(request.node.name)
            if trace_mode == "on" or test_failed:
                context.tracing.stop(path=str(trace_path))
                FrameworkLogger.get_logger().info(
                    "Trace saved for test %s to %s",
                    request.node.name,
                    trace_path,
                )
            else:
                context.tracing.stop()

        context.close()
        browser.close()


def _get_failure_error(report, call) -> str:
    if getattr(report, "longrepr", None):
        return str(report.longrepr)
    if getattr(call, "excinfo", None):
        return str(call.excinfo.getrepr())
    return f"Test failed during {report.when}"


def _attach_report_extras(item, report, call) -> None:
    if not report.failed:
        return

    error_text = _get_failure_error(report, call)
    html_extras: list = []

    screenshot_path = getattr(item, "_failure_screenshot_path", None)
    if report.when == "call" and screenshot_path is None:
        page = getattr(item, "funcargs", {}).get("browser_page")
        if page is not None:
            try:
                screenshot_path = CommonUtils(page).screenshot(
                    framework_config.screenshot_dir,
                    f"{item.name}.png",
                )
                setattr(item, "_failure_screenshot_path", screenshot_path)
                FrameworkLogger.get_logger().info(
                    "Failure screenshot saved for %s", screenshot_path
                )
            except Exception as error:
                error_text = f"{error_text}\n\nScreenshot capture failed: {error}"

    html_extras.append(extras.text(error_text, name="Failure Error"))

    allure.attach(
        error_text,
        name="Failure Error",
        attachment_type=allure.attachment_type.TEXT,
    )

    if screenshot_path:
        html_extras.append(
            extras.image(screenshot_path, name="Failure Screenshot")
        )
        allure.attach.file(
            screenshot_path,
            name="Failure Screenshot",
            attachment_type=allure.attachment_type.PNG,
        )

    existing_extras = getattr(report, "extra", [])
    report.extra = existing_extras + html_extras


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_setup(item):
    FrameworkLogger.configure(
        log_config.log_dir,
        log_config.log_level,
        log_config.log_to_console,
        test_name=item.name,
    )
    yield


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)
    _attach_report_extras(item, report, call)
