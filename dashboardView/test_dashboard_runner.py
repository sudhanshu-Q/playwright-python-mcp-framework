import sys
import threading
import time
from types import SimpleNamespace

import pytest

from config import conftest as framework_conftest
from config.conftest import (
    browser_name as browser_name_fixture,
    get_report_name,
    get_trace_mode,
    get_trace_path,
)
from utils.dashboard_runner import DashboardRunner
from utils.dashboard_utils import DashboardUtils
from utils.report_utils import ReportUtils
from utils.logger import FrameworkLogger


def test_dashboard_includes_runner_and_artifact_controls(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "traces").mkdir()
    (tmp_path / "traces" / "failed-test.zip").write_bytes(b"trace")
    (tmp_path / "logs").mkdir()
    (tmp_path / "logs" / "framework.log").write_text("run log", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_example.py").write_text(
        "def test_example():\n    assert True\n", encoding="utf-8"
    )
    (tmp_path / "api" / "tests").mkdir(parents=True)
    (tmp_path / "api" / "tests" / "test_health.py").write_text(
        "def test_health():\n    assert True\n", encoding="utf-8"
    )

    dashboard = DashboardUtils.generate(
        tmp_path / "reports",
        tmp_path / "reports" / "dashboard",
        ("chromium", "firefox"),
        "firefox",
    )
    content = dashboard.read_text(encoding="utf-8")

    assert 'id="run-tests-button"' in content
    assert '<option value="chromium">Chromium</option>' in content
    assert '<option value="firefox" selected>Firefox</option>' in content
    assert "Open trace viewer" in content
    assert "/logs/framework.log" in content
    assert "/api/run" in content
    assert "Available UI and API tests" in content
    assert "test_example" in content
    assert "test_health" in content
    assert "Run test" in content


def test_dashboard_runner_validates_browser_before_starting(tmp_path):
    runner = DashboardRunner(tmp_path, ("chromium", "firefox"))

    with pytest.raises(ValueError, match="Unsupported browser"):
        runner.start("webkit")


def test_browser_fixture_uses_dashboard_browser_selection(monkeypatch):
    request = type("Request", (), {"param": "chromium"})()
    monkeypatch.setenv("PLAYWRIGHT_TEST_BROWSER", "firefox")

    assert browser_name_fixture.__wrapped__(request) == "firefox"


def test_failure_listener_attaches_error_to_all_reports(monkeypatch):
    attachments = []
    monkeypatch.setattr(
        framework_conftest.allure,
        "attach",
        lambda *args, **kwargs: attachments.append((args, kwargs)),
    )
    report = SimpleNamespace(
        failed=True,
        when="call",
        longrepr="AssertionError: API request failed",
        extra=[],
    )
    item = SimpleNamespace(name="test_api_failure", funcargs={})

    framework_conftest._attach_report_extras(
        item,
        report,
        SimpleNamespace(excinfo=None),
    )

    assert attachments
    assert "API request failed" in attachments[0][0][0]
    assert any(extra.get("name") == "Failure Error" for extra in report.extra)


def test_trace_mode_can_be_forced_for_dashboard_runs(monkeypatch):
    monkeypatch.setenv("PLAYWRIGHT_TRACE_MODE", "on")
    assert get_trace_mode() == "on"


def test_trace_path_is_named_for_the_test_case():
    trace_path = get_trace_path("test_youtube_ui_in_browser")
    assert trace_path.name == "test_youtube_ui_in_browser.zip"


def test_report_name_uses_testcase_name(monkeypatch):
    monkeypatch.delenv("PYTEST_HTML_REPORT_NAME", raising=False)
    monkeypatch.delenv("PYTEST_SUITE", raising=False)
    config = SimpleNamespace(args=["tests/test_example.py::test_example"])

    assert get_report_name(config) == "test_example.html"


def test_report_name_uses_suite_name(monkeypatch):
    monkeypatch.setenv("PYTEST_HTML_REPORT_NAME", "smoke-suite.html")
    config = SimpleNamespace(args=["tests", "api/tests"])

    assert get_report_name(config) == "smoke-suite.html"


def test_browser_fixture_rejects_unsupported_dashboard_browser(monkeypatch):
    request = type("Request", (), {"param": "chromium"})()
    monkeypatch.setenv("PLAYWRIGHT_TEST_BROWSER", "opera")

    with pytest.raises(ValueError, match="Unsupported PLAYWRIGHT_TEST_BROWSER"):
        browser_name_fixture.__wrapped__(request)


def test_logger_names_file_after_test_case(tmp_path):
    logger = FrameworkLogger.configure(
        tmp_path,
        "INFO",
        console=False,
        test_name="test_youtube_ui[chromium]",
    )

    log_files = list(tmp_path.glob("test_youtube_ui-chromium-*.log"))
    assert log_files
    logger.info("test log entry")


def test_report_archiving_preserves_the_active_dashboard(tmp_path):
    report_root = tmp_path / "reports"
    dashboard_page = report_root / "dashboard" / "index.html"
    previous_pytest_report = report_root / "pytest" / "report.html"
    dashboard_page.parent.mkdir(parents=True)
    previous_pytest_report.parent.mkdir(parents=True)
    dashboard_page.write_text("dashboard", encoding="utf-8")
    previous_pytest_report.write_text("previous report", encoding="utf-8")

    archive = ReportUtils.archive_previous_reports(
        report_root,
        report_root / "archive",
        ("pytest",),
        ("dashboard",),
    )

    assert dashboard_page.read_text(encoding="utf-8") == "dashboard"
    assert archive is not None
    assert (archive / "pytest" / "report.html").is_file()


def test_dashboard_runner_starts_full_suite_with_browser_override(
    tmp_path, monkeypatch
):
    captured = {}
    process_finished = threading.Event()
    monkeypatch.setenv("PYTEST_ADDOPTS", "--collect-only")

    class FakeProcess:
        def poll(self):
            return 0 if process_finished.is_set() else None

        def wait(self):
            process_finished.wait(timeout=5)
            return 0

    def fake_popen(command, **kwargs):
        captured["command"] = command
        captured["popen"] = kwargs
        return FakeProcess()

    monkeypatch.setattr("utils.dashboard_runner.subprocess.Popen", fake_popen)
    runner = DashboardRunner(tmp_path, ("chromium", "firefox"))

    state = runner.start("firefox")

    assert state["status"] == "running"
    assert state["browser"] == "firefox"
    assert captured["command"] == [sys.executable, "-m", "pytest", "tests", "api/tests"]
    assert captured["popen"]["shell"] is False
    assert "PYTEST_ADDOPTS" not in captured["popen"]["env"]
    assert captured["popen"]["env"]["PLAYWRIGHT_TEST_BROWSER"] == "firefox"
    assert captured["popen"]["env"]["PLAYWRIGHT_TRACE_ENABLED"] == "true"
    assert captured["popen"]["env"]["PLAYWRIGHT_TRACE_MODE"] == "on"
    assert captured["popen"]["env"]["ALLURE_RUN_TIMESTAMP"] == state["run_id"]
    try:
        with pytest.raises(RuntimeError, match="already in progress"):
            runner.start("chromium")
    finally:
        process_finished.set()

    for _ in range(100):
        if runner.status()["status"] != "running":
            break
        time.sleep(0.01)
    assert runner.status()["status"] == "passed"


def test_dashboard_runner_starts_specific_test(tmp_path, monkeypatch):
    (tmp_path / "tests").mkdir()
    test_file = tmp_path / "tests" / "test_specific.py"
    test_file.write_text("def test_specific():\n    assert True\n", encoding="utf-8")
    captured = {}

    class FakeProcess:
        def poll(self):
            return None

        def wait(self):
            return 0

    def fake_popen(command, **kwargs):
        captured["command"] = command
        captured["popen"] = kwargs
        return FakeProcess()

    monkeypatch.setattr("utils.dashboard_runner.subprocess.Popen", fake_popen)
    runner = DashboardRunner(tmp_path, ("chromium", "firefox"))

    state = runner.start("chromium", "tests/test_specific.py::test_specific")

    assert state["test_id"] == "tests/test_specific.py::test_specific"
    assert state["pytest_url"] == "/reports/pytest/test_specific.html"
    assert captured["popen"]["env"]["PYTEST_HTML_REPORT_NAME"] == "test_specific.html"
    assert captured["command"][-1] == "tests/test_specific.py::test_specific"


def test_trace_viewer_only_accepts_existing_trace_in_trace_directory(
    tmp_path, monkeypatch
):
    trace_dir = tmp_path / "traces"
    trace_dir.mkdir()
    trace_file = trace_dir / "failed-test.zip"
    trace_file.write_bytes(b"trace")
    captured = {}

    def fake_popen(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs

    monkeypatch.setattr("utils.dashboard_runner.subprocess.Popen", fake_popen)
    runner = DashboardRunner(tmp_path, ("chromium",))

    runner.open_trace_viewer(trace_file.name)

    assert captured["command"][-2:] == ["show-trace", str(trace_file.resolve())]
    with pytest.raises(ValueError):
        runner.open_trace_viewer("..\\outside.zip")
    with pytest.raises(FileNotFoundError):
        runner.open_trace_viewer("missing.zip")
