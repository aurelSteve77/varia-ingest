"""Common interface of every public data source."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

import polars as pl

from varia_ingest.config import Settings


@dataclass(frozen=True)
class SourceInfo:
    name: str
    description: str
    url: str
    license: str
    commercial_use: bool
    """Whether the data may back a commercial product (Olist, for instance, may not)."""


class Source(ABC):
    info: SourceInfo

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @property
    def raw_dir(self) -> Path:
        path = self.settings.raw_dir / self.info.name
        path.mkdir(parents=True, exist_ok=True)
        return path

    @abstractmethod
    def fetch(self) -> None:
        """Download the raw files into ``raw_dir`` (idempotent)."""

    @abstractmethod
    def tables(self) -> dict[str, pl.DataFrame]:
        """Parse the raw files into clean, typed tables."""
