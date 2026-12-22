from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DashboardResource:
    host: str
    port: int
    url_path: str

    @classmethod
    def load(cls, properties_file: str | Path | None = None) -> "DashboardResource":
        path = (
            Path(properties_file)
            if properties_file is not None
            else Path(__file__).with_name("dashboard.properties")
        )

        properties: dict[str, str] = {}
        if not path.exists():
            raise FileNotFoundError(f"Dashboard resource file not found: {path}")

        for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            line = raw_line.strip()
            if not line or line.startswith(("#", "!")):
                continue
            if "=" not in line:
                raise ValueError(f"Invalid properties syntax in {path} at line {line_number}")

            key, value = line.split("=", 1)
            properties[key.strip()] = value.strip()

        def required(name: str) -> str:
            value = properties.get(name)
            if not value:
                raise KeyError(f"Missing '{name}' in {path}")
            return value

        url_path = required("dashboard_url_path")
        if not url_path.startswith("/"):
            url_path = f"/{url_path}"
        if not url_path.endswith("/"):
            url_path = f"{url_path}/"

        try:
            port = int(required("dashboard_port"))
        except ValueError as error:
            raise ValueError(f"'dashboard_port' must be an integer in {path}") from error

        return cls(
            host=required("dashboard_host"),
            port=port,
            url_path=url_path,
        )
