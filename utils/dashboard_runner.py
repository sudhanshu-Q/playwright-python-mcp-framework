import ast
import os
import re
import shutil
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

from utils.dashboard_utils import DashboardUtils


class DashboardRunner:
    """Runs one dashboard-triggered pytest session at a time."""

    def __init__(
        self,
        project_root: str | Path,
        supported_browsers: tuple[str, ...],
        report_dir: str | Path = "reports",
        dashboard_dir: str | Path = "dashboardView/dashboard",
        log_dir: str | Path = "logs",
    ) -> None:
        self.project_root = Path(project_root).resolve()
        self.report_root = (self.project_root / report_dir).resolve()
        self.dashboard_root = (self.project_root / dashboard_dir).resolve()
        self.log_root = (self.project_root / log_dir).resolve()
        self.trace_root = (self.project_root / "traces").resolve()
        self.supported_browsers = supported_browsers
        self._lock = threading.Lock()
        self._state: dict[str, Any] = {
            "status": "idle",
            "browser": None,
            "test_id": None,
            "exit_code": None,
            "log_url": None,
            "pytest_url": "/reports/pytest/test-report.html",
            "allure_url": None,
            "allure_status": None,
        }

    def start(self, browser: str, test_id: str | None = None) -> dict[str, Any]:
        if browser not in self.supported_browsers:
            raise ValueError(
                f"Unsupported browser '{browser}'. "
                f"Choose one of: {', '.join(self.supported_browsers)}."
            )
        if test_id:
            allowed_test_ids = {item["node_id"] for item in self.get_test_items()}
            if test_id not in allowed_test_ids:
                raise ValueError("Unknown or invalid test node ID.")

        with self._lock:
            if self._state["status"] == "running":
                raise RuntimeError("A test run is already in progress.")

            run_id = datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")
            if test_id:
                safe_test_name = re.sub(
                    r"[^A-Za-z0-9_.-]+", "-", test_id
                ).strip("-.") or "test"
                log_name = f"dashboard-run-{safe_test_name}-{run_id}.log"
            else:
                log_name = f"dashboard-run-all-{run_id}.log"
            log_path = self.log_root / log_name
            allure_name = f"allure-{run_id}"
            environment = os.environ.copy()
            environment.pop("PYTEST_ADDOPTS", None)
            environment["PLAYWRIGHT_TEST_BROWSER"] = browser
            environment["ALLURE_RUN_TIMESTAMP"] = run_id
            environment["PLAYWRIGHT_TRACE_ENABLED"] = "true"
            environment["PLAYWRIGHT_TRACE_MODE"] = "on"
            environment["PYTHONIOENCODING"] = "utf-8"
            report_name = (
                re.sub(
                    r"[^A-Za-z0-9_.-]+",
                    "-",
                    test_id.rsplit("::", 1)[-1],
                ).strip("-." )
                if test_id
                else "all-tests"
            )
            if not report_name:
                report_name = "test-report"
            if not report_name.endswith(".html"):
                report_name = f"{report_name}.html"
            environment["PYTEST_HTML_REPORT_NAME"] = report_name

            self.log_root.mkdir(parents=True, exist_ok=True)
            log_stream = log_path.open("w", encoding="utf-8")
            command = [sys.executable, "-m", "pytest"]
            if test_id:
                command.append(test_id)
            else:
                command.extend(["tests", "api/tests"])

            try:
                process = subprocess.Popen(
                    command,
                    cwd=self.project_root,
                    env=environment,
                    stdout=log_stream,
                    stderr=subprocess.STDOUT,
                    shell=False,
                )
            except OSError:
                log_stream.close()
                raise

            self._state = {
                "run_id": run_id,
                "status": "running",
                "browser": browser,
                "test_id": test_id,
                "exit_code": None,
                "log_url": f"/logs/{log_name}",
                "pytest_url": f"/reports/pytest/{report_name}",
                "allure_url": f"/reports/{allure_name}/report/index.html",
                "allure_status": "pending",
            }
            threading.Thread(
                target=self._wait_for_completion,
                args=(process, log_stream, log_path, allure_name),
                name=f"dashboard-run-{run_id}",
                daemon=True,
            ).start()
            return dict(self._state)

    def get_test_items(self) -> list[dict[str, str]]:
        items: list[dict[str, str]] = []
        for relative_dir in ("tests", "api/tests"):
            test_root = self.project_root / relative_dir
            if not test_root.is_dir():
                continue
            suite = "API" if relative_dir == "api/tests" else "UI"
            for test_file in sorted(test_root.glob("test*.py")):
                try:
                    tree = ast.parse(test_file.read_text(encoding="utf-8"))
                except (OSError, SyntaxError):
                    continue
                for node in ast.walk(tree):
                    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        continue
                    if not node.name.startswith("test_"):
                        continue
                    relative_file = test_file.relative_to(self.project_root).as_posix()
                    node_id = f"{relative_file}::{node.name}"
                    items.append({"node_id": node_id, "name": node.name, "suite": suite})
        return items

    def status(self) -> dict[str, Any]:
        with self._lock:
            return dict(self._state)

    def open_trace_viewer(self, name: str) -> None:
        trace_name = Path(name).name
        if trace_name != name or not trace_name.endswith(".zip"):
            raise ValueError("A trace ZIP filename is required.")

        trace_path = (self.trace_root / trace_name).resolve()
        if trace_path.parent != self.trace_root or not trace_path.is_file():
            raise FileNotFoundError(f"Trace not found: {trace_name}")

        options: dict[str, Any] = {
            "cwd": self.project_root,
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
            "close_fds": True,
        }
        if os.name == "nt":
            options["creationflags"] = (
                subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
            )
        else:
            options["start_new_session"] = True

        subprocess.Popen(
            [
                sys.executable,
                "-m",
                "playwright",
                "show-trace",
                str(trace_path),
            ],
            **options,
        )

    def _wait_for_completion(
        self,
        process: subprocess.Popen[bytes],
        log_stream: Any,
        log_path: Path,
        allure_name: str,
    ) -> None:
        exit_code = process.wait()
        log_stream.close()

        allure_status = self._generate_allure_report(log_path, allure_name)
        dashboard_error = None
        try:
            DashboardUtils.generate(
                self.report_root,
                self.dashboard_root,
                self.supported_browsers,
                self._state["browser"],
            )
        except OSError as error:
            dashboard_error = str(error)

        with self._lock:
            self._state["exit_code"] = exit_code
            self._state["status"] = "passed" if exit_code == 0 else "failed"
            self._state["allure_status"] = allure_status
            self._state["dashboard_error"] = dashboard_error

    def _generate_allure_report(self, log_path: Path, allure_name: str) -> str:
        allure_cli = shutil.which("allure")
        results_dir = self.report_root / allure_name / "results"
        report_dir = self.report_root / allure_name / "report"
        if allure_cli is None or not results_dir.is_dir():
            return "unavailable"

        command = [allure_cli, "generate", str(results_dir), "-o", str(report_dir), "--clean"]
        if os.name == "nt" and allure_cli.lower().endswith((".cmd", ".bat")):
            node = shutil.which("node")
            allure_script = (
                Path(allure_cli).parent / "node_modules" / "allure-commandline" / "bin" / "allure"
            )
            if node is None or not allure_script.is_file():
                return "unavailable"
            command = [
                node,
                str(allure_script),
                "generate",
                str(results_dir),
                "-o",
                str(report_dir),
                "--clean",
            ]

        try:
            with log_path.open("a", encoding="utf-8") as log_stream:
                result = subprocess.run(
                    command,
                    cwd=self.project_root,
                    stdout=log_stream,
                    stderr=subprocess.STDOUT,
                    shell=False,
                    check=False,
                )
        except OSError:
            return "failed"
        return "generated" if result.returncode == 0 else "failed"
