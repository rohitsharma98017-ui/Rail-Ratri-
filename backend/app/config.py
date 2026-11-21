"""Configuration management for RailRoute."""

from __future__ import annotations

import os
from pathlib import Path


class Settings:
    """Application settings loaded from environment or defaults."""

    def __init__(self) -> None:
        self.railway_api_key: str | None = os.getenv("RAILWAY_API_KEY")
        self.railway_api_base_url: str = os.getenv(
            "RAILWAY_API_BASE_URL", "https://indianrailways.p.rapidapi.com"
        )
        self.host: str = os.getenv("HOST", "127.0.0.1")
        self.port: int = int(os.getenv("PORT", "8000"))
        self.debug: bool = os.getenv("DEBUG", "false").lower() in ("true", "1")

        # Base directories
        self.base_dir: Path = Path(__file__).resolve().parent.parent.parent
        self.data_dir: Path = self.base_dir / "data"

    @property
    def has_live_api(self) -> bool:
        return bool(self.railway_api_key and self.railway_api_key.strip())


settings = Settings()
