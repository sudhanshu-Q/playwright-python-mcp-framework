import ast
import html
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote


class DashboardUtils:
    """Generates a standalone latest-run dashboard from Allure and pytest reports."""

    @staticmethod
    def get_latest_allure_results(report_dir: str | Path) -> tuple[Path | None, list[dict[str, Any]]]:
        report_root = Path(report_dir)
        allure_dirs = sorted(
            [path for path in report_root.glob("allure-*") if path.is_dir()],
            key=lambda path: path.name,
            reverse=True,
        )
        if not allure_dirs:
            return None, []

        latest_dir = allure_dirs[0]
        results_dir = latest_dir / "results"
        test_results: list[dict[str, Any]] = []

        if results_dir.exists():
            for result_file in sorted(results_dir.glob("*-result.json")):
                try:
                    test_results.append(json.loads(result_file.read_text(encoding="utf-8")))
                except (json.JSONDecodeError, OSError):
                    continue

        return latest_dir, test_results

    @staticmethod
    def parse_pytest_summary(pytest_report: str | Path) -> dict[str, str]:
        report_path = Path(pytest_report)
        if not report_path.exists():
            return {"status": "Not available", "summary": "pytest report not generated"}

        content = report_path.read_text(encoding="utf-8", errors="replace")
        plain_text = re.sub(r"<[^>]+>", " ", content)
        plain_text = re.sub(r"\s+", " ", html.unescape(plain_text)).strip()

        summary_match = re.search(
            r"(\d+\s+tests?\s+ran\s+in[^<\n]+)|"
            r"(\d+\s+(?:failed|passed|skipped|errors?|xfailed|xpassed)[^<\n]*)",
            content,
            re.IGNORECASE,
        )
        return {
            "status": "Available",
            "summary": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", summary_match.group(0))).strip()
            if summary_match else "pytest report available",
        }

    @staticmethod
    def collect_test_items(project_root: str | Path) -> list[dict[str, str]]:
        root = Path(project_root).resolve()
        items: list[dict[str, str]] = []
        for relative_dir in ("tests", "api/tests"):
            test_root = root / relative_dir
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
                    relative_file = test_file.relative_to(root).as_posix()
                    items.append({
                        "node_id": f"{relative_file}::{node.name}",
                        "name": node.name,
                        "suite": suite,
                    })
        return items

    @staticmethod
    def milliseconds_to_seconds(milliseconds: int | float | None) -> str:
        if milliseconds is None:
            return "-"
        return f"{float(milliseconds) / 1000:.2f}s"

    @classmethod
    def generate(
        cls,
        report_dir: str | Path,
        dashboard_dir: str | Path,
        supported_browsers: tuple[str, ...] = ("chromium", "firefox", "webkit"),
        default_browser: str | None = None,
        test_items: list[dict[str, str]] | None = None,
    ) -> Path:
        report_root = Path(report_dir).resolve()
        dashboard_root = Path(dashboard_dir)
        dashboard_root.mkdir(parents=True, exist_ok=True)
        if test_items is None:
            test_items = cls.collect_test_items(report_root.parent)

        latest_allure_dir, test_results = cls.get_latest_allure_results(report_root)
        pytest_report_dir = report_root / "pytest"
        pytest_reports = (
            sorted(pytest_report_dir.glob("*.html"), key=lambda path: path.stat().st_mtime, reverse=True)
            if pytest_report_dir.exists()
            else []
        )
        pytest_report = pytest_reports[0] if pytest_reports else pytest_report_dir / "test-report.html"
        pytest_summary = cls.parse_pytest_summary(pytest_report)

        status_counts = {"passed": 0, "failed": 0, "skipped": 0, "broken": 0, "unknown": 0}
        rows: list[str] = []

        for result in test_results:
            status = str(result.get("status", "unknown")).lower()
            if status not in status_counts:
                status = "unknown"
            status_counts[status] += 1

            labels = {
                label.get("name"): label.get("value")
                for label in result.get("labels", [])
                if isinstance(label, dict)
            }
            duration = cls.milliseconds_to_seconds(
                (result.get("stop") or 0) - (result.get("start") or 0)
                if result.get("stop") is not None and result.get("start") is not None
                else None
            )
            name = html.escape(str(result.get("name", "Unnamed test")))
            full_name = html.escape(str(result.get("fullName", "-")))
            description = html.escape(str(result.get("description", "-")))
            status_text = html.escape(status.upper())

            rows.append(
                f'<tr><td><span class="status {status}">{status_text}</span></td>'
                f'<td><strong>{name}</strong><div class="muted">{full_name}</div></td>'
                f'<td>{description}</td>'
                f'<td>{html.escape(str(labels.get("tag", "-")))}</td>'
                f'<td>{duration}</td></tr>'
            )

        total = len(test_results)
        passed = status_counts["passed"]
        failed = status_counts["failed"]
        skipped = status_counts["skipped"]
        broken = status_counts["broken"]
        unknown = status_counts["unknown"]

        allure_name = latest_allure_dir.name if latest_allure_dir else "Not available"
        generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        allure_link = "Allure report not available"
        if latest_allure_dir:
            static_report = latest_allure_dir / "report" / "index.html"
            if static_report.is_file():
                allure_link = (
                    f'<a href="../{html.escape(latest_allure_dir.name)}/report/index.html" '
                    'target="_blank">Open Allure report</a>'
                )
            else:
                allure_link = "Allure HTML report not generated"
        pytest_link = (
            f'<a href="../pytest/{quote(pytest_report.name)}" target="_blank">Open pytest report</a>'
            if pytest_report.exists() else "pytest report not available"
        )

        trace_links = ""
        traces_dir = report_root.parent / "traces"
        if traces_dir.exists():
            trace_files = sorted(
                traces_dir.glob("*.zip"),
                key=lambda trace_file: trace_file.stat().st_mtime,
                reverse=True,
            )
            trace_links = "".join(
                f'<div class="artifact-item"><a class="link-card" '
                f'href="/traces/{quote(trace_file.name)}" download>{html.escape(trace_file.name)}</a>'
                f'<button class="secondary-button" type="button" data-trace="{html.escape(trace_file.name, quote=True)}">'
                "Open trace viewer</button></div>"
                for trace_file in trace_files[:10]
            )

        screenshot_links = ""
        screenshot_dir = report_root.parent / "screenshots"
        if screenshot_dir.exists():
            screenshot_files = sorted(
                screenshot_dir.glob("*.png"),
                key=lambda screenshot_file: screenshot_file.stat().st_mtime,
                reverse=True,
            )
            screenshot_links = "".join(
                f'<a class="link-card" href="/screenshots/{quote(screenshot_file.name)}" '
                f'target="_blank">{html.escape(screenshot_file.name)}</a>'
                for screenshot_file in screenshot_files[:10]
            )

        log_links = ""
        log_dir = report_root.parent / "logs"
        if log_dir.exists():
            log_files = sorted(
                log_dir.glob("*.log"),
                key=lambda log_file: log_file.stat().st_mtime,
                reverse=True,
            )
            log_links = "".join(
                f'<a class="link-card" href="/logs/{quote(log_file.name)}" '
                f'target="_blank">{html.escape(log_file.name)}</a>'
                for log_file in log_files[:10]
            )

        test_items_rows = "".join(
            f'<tr><td><span class="suite {html.escape(item["suite"].lower(), quote=True)}">'
            f'{html.escape(item["suite"])}</span></td>'
            f'<td><strong>{html.escape(item["name"])}</strong>'
            f'<div class="muted">{html.escape(item["node_id"])}</div></td>'
            f'<td><button class="run-test-button" type="button" data-test-id="'
            f'{html.escape(item["node_id"], quote=True)}">Run test</button></td></tr>'
            for item in test_items
        )

        browser_options = "".join(
            f'<option value="{html.escape(browser, quote=True)}"'
            f'{" selected" if browser == default_browser else ""}>'
            f'{html.escape(browser.title())}</option>'
            for browser in supported_browsers
        )

        page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Latest Test Report Dashboard</title>
  <style>
    :root {{ --bg:#0f172a; --card:#111c33; --text:#e5edf8; --muted:#94a3b8; --border:#263653; --passed:#22c55e; --failed:#ef4444; --skipped:#eab308; --broken:#f97316; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:Segoe UI,Arial,sans-serif; background:var(--bg); color:var(--text); }}
    main {{ max-width:1200px; margin:auto; padding:28px 20px 60px; }}
    h1 {{ margin:0 0 6px; }}
    h2 {{ margin:24px 0 12px; font-size:18px; }}
    .muted {{ color:var(--muted); font-size:12px; margin-top:4px; }}
    .toolbar {{ display:flex; justify-content:space-between; gap:16px; align-items:flex-start; margin-bottom:20px; }}
    .cards {{ display:grid; grid-template-columns:repeat(6,minmax(120px,1fr)); gap:12px; margin:18px 0; }}
    .card {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:16px; }}
    .card strong {{ display:block; font-size:26px; }}
    .card span {{ color:var(--muted); }}
    .report-links {{ display:flex; gap:10px; flex-wrap:wrap; }}
    .run-panel {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:18px; margin:22px 0; }}
    .run-controls {{ display:flex; gap:10px; align-items:center; flex-wrap:wrap; }}
    select,button {{ font:inherit; border-radius:6px; padding:9px 12px; }}
    select {{ color:var(--text); background:var(--bg); border:1px solid var(--border); }}
    button {{ color:#fff; background:#2563eb; border:0; cursor:pointer; }}
    button:disabled {{ opacity:.55; cursor:wait; }}
    .secondary-button {{ background:#334155; margin:4px 6px; }}
    .run-test-button {{ background:#059669; white-space:nowrap; }}
    .suite {{ border-radius:999px; padding:4px 8px; font-size:11px; font-weight:700; }}
    .suite.ui {{ background:rgba(59,130,246,.18); color:#93c5fd; }}
    .suite.api {{ background:rgba(168,85,247,.18); color:#d8b4fe; }}
    .run-status {{ min-height:20px; }}
    .artifact-item {{ display:flex; align-items:center; flex-wrap:wrap; }}
    a {{ color:#93c5fd; text-decoration:none; }}
    a:hover {{ text-decoration:underline; }}
    .link-card {{ display:inline-block; background:var(--card); border:1px solid var(--border); border-radius:8px; padding:10px 12px; margin:4px 6px 4px 0; }}
    table {{ width:100%; border-collapse:collapse; background:var(--card); border:1px solid var(--border); border-radius:10px; overflow:hidden; }}
    th,td {{ text-align:left; padding:12px; border-bottom:1px solid var(--border); vertical-align:top; }}
    th {{ color:var(--muted); font-size:12px; text-transform:uppercase; }}
    tr:last-child td {{ border-bottom:none; }}
    .status {{ border-radius:999px; padding:4px 8px; font-size:11px; font-weight:700; }}
    .status.passed {{ background:rgba(34,197,94,.18); color:#86efac; }}
    .status.failed {{ background:rgba(239,68,68,.18); color:#fca5a5; }}
    .status.skipped {{ background:rgba(234,179,8,.18); color:#fde68a; }}
    .status.broken {{ background:rgba(249,115,22,.18); color:#fdba74; }}
    .status.unknown {{ background:rgba(148,163,184,.18); color:#cbd5e1; }}
    @media(max-width:900px) {{ .cards {{ grid-template-columns:repeat(3,1fr); }} th:nth-child(3),td:nth-child(3) {{ display:none; }} }}
  </style>
</head>
<body>
<main>
  <div class="toolbar">
    <div>
      <h1>Latest Test Report</h1>
      <div class="muted">Allure run: {html.escape(allure_name)} · Generated: {html.escape(generated_at)}</div>
    </div>
  </div>

  <section class="run-panel" aria-labelledby="run-tests-heading">
    <h2 id="run-tests-heading">Run tests</h2>
    <p class="muted">Run the complete pytest suite in the selected browser.</p>
    <div class="run-controls">
      <label for="browser-select">Browser</label>
      <select id="browser-select">{browser_options}</select>
      <button id="run-tests-button" type="button">Run all tests</button>
    </div>
    <p id="run-status" class="run-status muted" role="status">No dashboard test run started.</p>
    <div id="run-artifacts" class="report-links"></div>
  </section>

  <h2>Available UI and API tests</h2>
  <table>
    <thead><tr><th>Suite</th><th>Test</th><th>Action</th></tr></thead>
    <tbody>{test_items_rows if test_items_rows else '<tr><td colspan="3" class="muted">No UI or API tests found.</td></tr>'}</tbody>
  </table>

  <div class="cards">
    <div class="card"><strong>{total}</strong><span>Total</span></div>
    <div class="card"><strong>{passed}</strong><span>Passed</span></div>
    <div class="card"><strong>{failed}</strong><span>Failed</span></div>
    <div class="card"><strong>{skipped}</strong><span>Skipped</span></div>
    <div class="card"><strong>{broken}</strong><span>Broken</span></div>
    <div class="card"><strong>{unknown}</strong><span>Unknown</span></div>
  </div>

  <h2>Report Sources</h2>
  <div class="report-links">
    {allure_link}
    {pytest_link}
  </div>
  <p class="muted">pytest: {html.escape(pytest_summary['status'])} — {html.escape(pytest_summary['summary'])}</p>

  <h2>Latest Test Details</h2>
  <table>
    <thead><tr><th>Status</th><th>Test</th><th>Description</th><th>Tag</th><th>Duration</th></tr></thead>
    <tbody>{''.join(rows) if rows else '<tr><td colspan="5" class="muted">No Allure test results found for the latest run.</td></tr>'}</tbody>
  </table>

  <h2>Recent Traces</h2>
  <div>{trace_links or '<span class="muted">No traces available.</span>'}</div>

  <h2>Recent Logs</h2>
  <div>{log_links or '<span class="muted">No logs available.</span>'}</div>

  <h2>Recent Screenshots</h2>
  <div>{screenshot_links or '<span class="muted">No screenshots available.</span>'}</div>
</main>
<script>
  const runButton = document.getElementById("run-tests-button");
  const runStatus = document.getElementById("run-status");
  const runArtifacts = document.getElementById("run-artifacts");
  let pollTimer = null;
  let lastRunId = null;
  let lastRunStatus = null;

  function addRunLink(label, href) {{
    const link = document.createElement("a");
    link.className = "link-card";
    link.href = href;
    link.target = "_blank";
    link.rel = "noopener";
    link.textContent = label;
    runArtifacts.appendChild(link);
  }}

  function showRun(state) {{
    if (state.status === "idle") {{
      runStatus.textContent = "No dashboard test run started.";
      runButton.disabled = false;
      runArtifacts.replaceChildren();
      return;
    }}
    runStatus.textContent = `Run ${{state.run_id || ""}}: ${{state.status}}`
      + (state.test_id ? ` — ${{state.test_id}}` : "")
      + (state.browser ? ` in ${{state.browser}}` : "")
      + (state.exit_code !== null ? ` (exit code ${{state.exit_code}})` : "");
    runButton.disabled = state.status === "running";
    runArtifacts.replaceChildren();
    if (state.log_url) addRunLink("Open run log", state.log_url);
    if (state.pytest_url) addRunLink("Open pytest report", state.pytest_url);
    if (state.allure_status === "generated" && state.allure_url) {{
      addRunLink("Open Allure report", state.allure_url);
    }} else if (state.allure_status === "unavailable") {{
      runStatus.textContent += " — Allure CLI unavailable; see run log.";
    }} else if (state.allure_status === "failed") {{
      runStatus.textContent += " — Allure report generation failed; see run log.";
    }}
    if (state.dashboard_error) {{
      runStatus.textContent += ` — Dashboard refresh failed: ${{state.dashboard_error}}`;
    }}
    if (
      lastRunId === state.run_id
      && lastRunStatus === "running"
      && state.status !== "running"
    ) {{
      setTimeout(() => window.location.reload(), 1500);
    }}
    lastRunId = state.run_id;
    lastRunStatus = state.status;
    if (state.status === "running") {{
      clearTimeout(pollTimer);
      pollTimer = setTimeout(refreshRunStatus, 1500);
    }}
  }}

  async function refreshRunStatus() {{
    try {{
      const response = await fetch("/api/status", {{cache: "no-store"}});
      const state = await response.json();
      if (!response.ok) throw new Error(state.error || "Could not read run status.");
      showRun(state);
    }} catch (error) {{
      runStatus.textContent = error.message;
    }}
  }}

  document.querySelectorAll("[data-test-id]").forEach((button) => {{
    button.addEventListener("click", async () => {{
      runButton.disabled = true;
      button.disabled = true;
      runStatus.textContent = `Starting ${{button.dataset.testId}}...`;
      try {{
        const response = await fetch("/api/run", {{
          method: "POST",
          headers: {{"Content-Type": "application/json"}},
          body: JSON.stringify({{
            browser: document.getElementById("browser-select").value,
            test_id: button.dataset.testId
          }})
        }});
        const state = await response.json();
        if (!response.ok) throw new Error(state.error || "Could not start the test.");
        showRun(state);
      }} catch (error) {{
        button.disabled = false;
        runButton.disabled = false;
        runStatus.textContent = error.message;
      }}
    }});
  }});

  runButton.addEventListener("click", async () => {{
    runButton.disabled = true;
    runStatus.textContent = "Starting pytest...";
    try {{
      const response = await fetch("/api/run", {{
        method: "POST",
        headers: {{"Content-Type": "application/json"}},
        body: JSON.stringify({{browser: document.getElementById("browser-select").value}})
      }});
      const state = await response.json();
      if (!response.ok) throw new Error(state.error || "Could not start pytest.");
      showRun(state);
    }} catch (error) {{
      runButton.disabled = false;
      runStatus.textContent = error.message;
    }}
  }});

  document.querySelectorAll("[data-trace]").forEach((button) => {{
    button.addEventListener("click", async () => {{
      runStatus.textContent = "Starting local trace viewer...";
      try {{
        const response = await fetch("/api/open-trace", {{
          method: "POST",
          headers: {{"Content-Type": "application/json"}},
          body: JSON.stringify({{name: button.dataset.trace}})
        }});
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Could not open trace viewer.");
        runStatus.textContent = result.message;
      }} catch (error) {{
        runStatus.textContent = error.message;
      }}
    }});
  }});

  refreshRunStatus();
</script>
</body>
</html>
"""

        dashboard_path = dashboard_root / "index.html"
        dashboard_path.write_text(page, encoding="utf-8")
        return dashboard_path
