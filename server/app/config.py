from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


_load_env_file(BASE_DIR / "server" / ".env")


@dataclass(slots=True)
class Settings:
    app_host: str = os.getenv("APP_HOST", "0.0.0.0")
    app_port: int = int(os.getenv("APP_PORT", "8000"))
    db_path: Path = BASE_DIR / os.getenv("DB_PATH", "server/data/ir_control.db")
    mqtt_host: str = os.getenv("MQTT_HOST", "127.0.0.1")
    mqtt_port: int = int(os.getenv("MQTT_PORT", "1883"))
    mqtt_username: str = os.getenv("MQTT_USERNAME", "")
    mqtt_password: str = os.getenv("MQTT_PASSWORD", "")
    mqtt_client_id: str = os.getenv("MQTT_CLIENT_ID", "ir-control-server")
    mqtt_keepalive: int = int(os.getenv("MQTT_KEEPALIVE", "60"))
    mqtt_topic_prefix: str = os.getenv("MQTT_TOPIC_PREFIX", "home/ir").rstrip("/")
    access_token: str = os.getenv("ACCESS_TOKEN", "")
    allow_private_networks: bool = os.getenv("ALLOW_PRIVATE_NETWORKS", "true").lower() == "true"
    allowed_ips_raw: str = os.getenv("ALLOWED_IPS", "127.0.0.1")

    @property
    def allowed_ips(self) -> set[str]:
        return {ip.strip() for ip in self.allowed_ips_raw.split(",") if ip.strip()}


settings = Settings()
