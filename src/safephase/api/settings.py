"""Environment-backed local API settings."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    host: str = "127.0.0.1"
    port: int = 8000
    database_path: Path = Path("data/safephase.db")
    model_config_path: Path = Path("config/model.example.yaml")
    intersection_config_path: Path = Path("config/intersection.example.yaml")
    hardware_config_path: Path = Path("config/hardware.example.yaml")
    hardware_enabled: bool = False
    cors_origins: tuple[str, ...] = ("http://127.0.0.1:5173", "http://localhost:5173")

    @classmethod
    def from_env(cls) -> "Settings":
        database_url = os.getenv("DATABASE_URL", "sqlite:///./data/safephase.db")
        if database_url.startswith("sqlite:///./"):
            db_path = Path(database_url.removeprefix("sqlite:///./"))
        elif database_url.startswith("sqlite:///"):
            db_path = Path(database_url.removeprefix("sqlite:///"))
        else:
            raise ValueError("Only a local SQLite DATABASE_URL is supported")
        cors = tuple(value.strip() for value in os.getenv(
            "CORS_ORIGINS", "http://127.0.0.1:5173,http://localhost:5173").split(",") if value.strip())
        return cls(
            host=os.getenv("BACKEND_HOST", "127.0.0.1"),
            port=int(os.getenv("BACKEND_PORT", "8000")),
            database_path=db_path,
            model_config_path=Path(os.getenv("MODEL_CONFIG", "config/model.example.yaml")),
            intersection_config_path=Path(os.getenv("INTERSECTION_CONFIG", "config/intersection.example.yaml")),
            hardware_config_path=Path(os.getenv("HARDWARE_CONFIG", "config/hardware.example.yaml")),
            hardware_enabled=os.getenv("HARDWARE_ENABLED", "false").lower() in {"1", "true", "yes"},
            cors_origins=cors,
        )
