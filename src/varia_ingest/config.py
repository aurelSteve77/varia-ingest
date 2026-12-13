"""Runtime settings, read from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    data_dir: Path = field(default_factory=lambda: Path(os.getenv("VARIA_DATA_DIR", "data")))
    user_agent: str | None = field(default_factory=lambda: os.getenv("VARIA_USER_AGENT"))
    """Required by SEC EDGAR: ``"Varia research your.name@example.com"``."""
    max_requests_per_second: float = 8.0
    """Stay under the SEC limit of 10 requests per second."""

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def curated_dir(self) -> Path:
        return self.data_dir / "curated"

    @property
    def warehouse_path(self) -> Path:
        return self.data_dir / "varia_public.duckdb"
