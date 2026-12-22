import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ApiConfig:
    base_url: str
    timeout_ms: int


def _read_properties(path: Path) -> dict[str, str]:
    properties: dict[str, str] = {}
    if not path.exists():
        return properties

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith(("#", "!")):
            continue
        if "=" not in line:
            raise ValueError(f"Invalid API properties syntax: {line}")
        key, value = line.split("=", 1)
        properties[key.strip()] = value.strip()
    return properties


_properties = _read_properties(Path(__file__).with_name("api_config.properties"))
api_config = ApiConfig(
    base_url=os.getenv("API_BASE_URL", _properties.get("api_base_url", "https://jsonplaceholder.typicode.com")).rstrip("/"),
    timeout_ms=int(os.getenv("API_TIMEOUT_MS", _properties.get("api_timeout_ms", "30000"))),
)
