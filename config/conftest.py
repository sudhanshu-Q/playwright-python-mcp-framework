from pathlib import Path
import os

import pytest
from playwright.sync_api import sync_playwright
from config.settings import config as framework_config, log_config
from utils.common_utils import CommonUtils
from utils.dashboard_utils import DashboardUtils
from utils.report_utils import ReportUtils
from utils.logger import FrameworkLogger


ALLURE_RESULTS_DIR: Path | None = None
ALLURE_REPORT_DIR: Path | None = None
ALLURE_TIMESTAMP: str | None = None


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

        if test_failed:
            CommonUtils(page).screenshot(
                framework_config.screenshot_dir,
                f"{request.node.name}.png",
            )

        context.close()
        browser.close()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)
