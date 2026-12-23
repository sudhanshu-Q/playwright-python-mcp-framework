import http.server
import ipaddress
import json
import os
import socket
import threading
import urllib.parse
import webbrowser
from pathlib import Path
from typing import Any

from config.settings import config as framework_config
from resources.dashboard_resource import DashboardResource
from utils.dashboard_runner import DashboardRunner
from utils.dashboard_utils import DashboardUtils


PROJECT_ROOT = Path(__file__).resolve().parent.parent
os.chdir(PROJECT_ROOT)
REPORT_DIR = PROJECT_ROOT / framework_config.report_dir
DASHBOARD_DIR = PROJECT_ROOT / framework_config.dashboard_dir
DASHBOARD_RESOURCE = DashboardResource.load()
DASHBOARD_URL = (
    f"http://{DASHBOARD_RESOURCE.host}:{DASHBOARD_RESOURCE.port}"
    f"{DASHBOARD_RESOURCE.url_path}"
)

runner = DashboardRunner(
    PROJECT_ROOT,
    framework_config.supported_browsers,
    framework_config.report_dir,
    framework_config.dashboard_dir,
)


class DashboardRequestHandler(http.server.SimpleHTTPRequestHandler):
    """Serves dashboard artifacts and a small, local-only test runner API."""

    def translate_path(self, path: str) -> str:
        decoded_path = urllib.parse.unquote(urllib.parse.urlsplit(path).path)
        if (
            "\\" in decoded_path
            or "\x00" in decoded_path
            or any(part in {".", ".."} for part in decoded_path.split("/"))
        ):
            return str(PROJECT_ROOT / "__not_found__")

        dashboard_url_path = DASHBOARD_RESOURCE.url_path.rstrip("/")
        if decoded_path == dashboard_url_path or decoded_path.startswith(
            f"{dashboard_url_path}/"
        ):
            suffix = decoded_path[len(dashboard_url_path):].strip("/")
            dashboard_root = DASHBOARD_DIR.resolve()
            candidate = (
                dashboard_root.joinpath(*suffix.split("/")).resolve()
                if suffix
                else dashboard_root
            )
            if candidate.is_relative_to(dashboard_root) and (
                candidate.is_file()
                or (candidate.is_dir() and (candidate / "index.html").is_file())
            ):
                return str(candidate)
            return str(PROJECT_ROOT / "__not_found__")

        parts = decoded_path.strip("/").split("/")
        if (
            not parts
            or parts[0] not in {"reports", "traces", "logs", "screenshots"}
        ):
            return str(PROJECT_ROOT / "__not_found__")

        root = (PROJECT_ROOT / parts[0]).resolve()
        candidate = root.joinpath(*parts[1:]).resolve()
        if not candidate.is_relative_to(root):
            return str(PROJECT_ROOT / "__not_found__")
        if candidate.is_file() or (
            candidate.is_dir() and (candidate / "index.html").is_file()
        ):
            return str(candidate)
        return str(PROJECT_ROOT / "__not_found__")

    def do_GET(self) -> None:
        request_path = urllib.parse.urlsplit(self.path).path
        if request_path == "/":
            self.send_response(302)
            self.send_header("Location", DASHBOARD_RESOURCE.url_path)
            self.end_headers()
            return
        if request_path == "/api/status":
            self._send_json(200, runner.status())
            return
        if request_path == "/api/tests":
            self._send_json(200, {"tests": runner.get_test_items()})
            return
        super().do_GET()

    def do_POST(self) -> None:
        if not self._is_local_request():
            self._send_json(403, {"error": "Dashboard actions are local-only."})
            return

        origin = self.headers.get("Origin")
        if origin and origin.rstrip("/") != f"http://{self.headers.get('Host', '')}":
            self._send_json(403, {"error": "Request origin is not allowed."})
            return

        request_path = urllib.parse.urlsplit(self.path).path
        if request_path == "/api/run":
            self._start_run()
        elif request_path == "/api/open-trace":
            self._open_trace()
        else:
            self._send_json(404, {"error": "Endpoint not found."})

    def _start_run(self) -> None:
        payload = self._read_json()
        if payload is None:
            return
        browser = payload.get("browser")
        test_id = payload.get("test_id")
        if test_id is not None and not isinstance(test_id, str):
            self._send_json(400, {"error": "Invalid test node ID."})
            return
        if not isinstance(browser, str):
            self._send_json(400, {"error": "Choose a supported browser."})
            return

        try:
            run = runner.start(browser, test_id=test_id)
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
            return
        except RuntimeError as error:
            self._send_json(409, {"error": str(error)})
            return
        except OSError as error:
            self._send_json(500, {"error": f"Could not start pytest: {error}"})
            return

        self._send_json(202, run)

    def _open_trace(self) -> None:
        payload = self._read_json()
        if payload is None:
            return
        name = payload.get("name")
        if not isinstance(name, str):
            self._send_json(400, {"error": "Choose a trace ZIP file."})
            return

        try:
            runner.open_trace_viewer(name)
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
            return
        except FileNotFoundError as error:
            self._send_json(404, {"error": str(error)})
            return
        except OSError as error:
            self._send_json(500, {"error": f"Could not open trace viewer: {error}"})
            return

        self._send_json(202, {"message": f"Opening trace viewer for {name}."})

    def _read_json(self) -> dict[str, Any] | None:
        if self.headers.get_content_type() != "application/json":
            self._send_json(415, {"error": "Content-Type must be application/json."})
            return None

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"error": "Invalid Content-Length."})
            return None
        if content_length <= 0 or content_length > 4096:
            self._send_json(400, {"error": "Request body must be between 1 and 4096 bytes."})
            return None

        try:
            payload = json.loads(self.rfile.read(content_length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send_json(400, {"error": "Request body must be valid JSON."})
            return None
        if not isinstance(payload, dict):
            self._send_json(400, {"error": "Request body must be a JSON object."})
            return None
        return payload

    def _is_local_request(self) -> bool:
        try:
            return ipaddress.ip_address(self.client_address[0]).is_loopback
        except ValueError:
            return False

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, format: str, *args: Any) -> None:
        print(f"Dashboard: {format % args}")


def _ensure_loopback_host(host: str) -> None:
    addresses = {
        result[4][0] for result in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    }
    if not addresses or any(
        not ipaddress.ip_address(address.split("%", 1)[0]).is_loopback
        for address in addresses
    ):
        raise ValueError("The dashboard test runner can only bind to a loopback host.")


def main() -> None:
    _ensure_loopback_host(DASHBOARD_RESOURCE.host)
    DashboardUtils.generate(
        REPORT_DIR,
        DASHBOARD_DIR,
        framework_config.supported_browsers,
        framework_config.browser_name,
    )
    server = http.server.ThreadingHTTPServer(
        (DASHBOARD_RESOURCE.host, DASHBOARD_RESOURCE.port),
        DashboardRequestHandler,
    )
    server.daemon_threads = True
    webbrowser.open(DASHBOARD_URL)
    print(f"Dashboard running at {DASHBOARD_URL}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
