from dataclasses import dataclass
import os
from pathlib import Path


class PropertiesConfig:
    """Reads framework URL and browser settings from a properties file."""

    def __init__(
        self,
        properties_file: str | Path = Path(__file__).with_name("config.properties"),
    ) -> None:
        self.properties_file = Path(properties_file)
        self._properties = self._read_properties()

    def _read_properties(self) -> dict[str, str]:
        properties: dict[str, str] = {}

        if not self.properties_file.exists():
            return properties

        for line_number, raw_line in enumerate(
            self.properties_file.read_text(encoding="utf-8").splitlines(), start=1
        ):
            line = raw_line.strip()
            if not line or line.startswith(("#", "!")):
                continue

            separator = "=" if "=" in line else ":" if ":" in line else None
            if separator is None:
                raise ValueError(
                    f"Invalid properties syntax in {self.properties_file} "
                    f"at line {line_number}: {raw_line}"
                )

            key, value = line.split(separator, 1)
            properties[key.strip()] = value.strip()

        return properties

    def get_optional(self, name: str) -> str | None:
        value = self._properties.get(name)
        return value.strip() if value and value.strip() else None

    def get_required(self, name: str) -> str:
        value = self._properties.get(name)
        if value is None or not value.strip():
            raise KeyError(f"Missing '{name}' in {self.properties_file}")
        return value.strip()

    def get_bool(self, name: str) -> bool:
        value = self.get_required(name).lower()
        if value not in {"true", "false"}:
            raise ValueError(f"'{name}' must be true or false in {self.properties_file}")
        return value == "true"

    def get_int(self, name: str) -> int:
        try:
            return int(self.get_required(name))
        except ValueError as error:
            raise ValueError(f"'{name}' must be an integer in {self.properties_file}") from error

    def get_browser_name(self) -> str:
        browser_name = self.get_required("browser_name").lower()
        return "chromium" if browser_name == "chrome" else browser_name


@dataclass(frozen=True)
class TestConfig:
    browser_name: str
    browser_channel: str | None
    headless: bool
    slow_mo: int
    default_timeout_ms: int
    screenshot_dir: str
    trace_dir: str
    trace_enabled: bool
    trace_mode: str
    report_dir: str
    archive_dir: str
    dashboard_dir: str
    supported_browsers: tuple[str, ...]


@dataclass(frozen=True)
class LogConfig:
    log_dir: str
    log_level: str
    log_to_console: bool


_properties = PropertiesConfig()
_log_properties = PropertiesConfig(Path(__file__).with_name("log.properties"))
_browser_name = os.getenv("PLAYWRIGHT_TEST_BROWSER", _properties.get_browser_name()).lower()
if _browser_name == "chrome":
    _browser_name = "chromium"
_browser_channel = os.getenv("PLAYWRIGHT_TEST_BROWSER_CHANNEL", _properties.get_optional("browser_channel") or "") or None


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    value = value.strip().lower()
    if value not in {"true", "false"}:
        raise ValueError(f"{name} must be true or false")
    return value == "true"

log_config = LogConfig(
    log_dir=_log_properties.get_required("log_dir"),
    log_level=_log_properties.get_required("log_level").upper(),
    log_to_console=_log_properties.get_bool("log_to_console"),
)

config = TestConfig(
    browser_name=_browser_name,
    browser_channel=_browser_channel,
    headless=_env_bool("PLAYWRIGHT_HEADLESS", _properties.get_bool("headless")),
    slow_mo=_properties.get_int("slow_mo"),
    default_timeout_ms=_properties.get_int("default_timeout_ms"),
    screenshot_dir=_properties.get_required("screenshot_dir"),
    trace_dir=_properties.get_required("trace_dir"),
    trace_enabled=_properties.get_bool("trace_enabled"),
    trace_mode=_properties.get_required("trace_mode").lower(),
    report_dir=_properties.get_required("report_dir"),
    archive_dir=_properties.get_required("archive_dir"),
    dashboard_dir=_properties.get_required("dashboard_dir"),
    supported_browsers=tuple(
        browser.strip()
        for browser in _properties.get_required("supported_browsers").split(",")
    ),
)
