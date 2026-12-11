"""Application configuration loaded from environment variables with safe defaults."""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv_if_present() -> None:
    """Load key=value pairs from .env at the project root if it exists."""
    env_path = PROJECT_ROOT / ".env"
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_dotenv_if_present()


def _resolve_path(raw_path: str) -> Path:
    path = Path(raw_path)
    return path if path.is_absolute() else (PROJECT_ROOT / path)


class Settings:
    """Central configuration container for paths, server settings, and CORS."""

    APP_NAME: str = os.getenv(
        "APP_NAME", "AI-Powered Network Intrusion Detection System"
    )
    APP_VERSION: str = "1.0.0"
    API_HOST: str = os.getenv("API_HOST", "127.0.0.1")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))

    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
    ]

    SQLITE_DB_PATH: Path = _resolve_path(
        os.getenv("SQLITE_DB_PATH", "backend/nids_database.db")
    )
    DATA_PATH: Path = _resolve_path(
        os.getenv("DATA_PATH", "data/sample_network_flows.csv")
    )
    MODEL_DIR: Path = _resolve_path(os.getenv("MODEL_DIR", "models/artifacts"))

    AUTO_SEED_SAMPLE_DATA: bool = (
        os.getenv("AUTO_SEED_SAMPLE_DATA", "true").lower() == "true"
    )
    SEED_RECORD_LIMIT: int = int(os.getenv("SEED_RECORD_LIMIT", "120"))


settings = Settings()
