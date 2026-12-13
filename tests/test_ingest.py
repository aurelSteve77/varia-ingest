from __future__ import annotations

import time
from pathlib import Path

import polars as pl
import pytest

from varia_ingest.config import Settings
from varia_ingest.http import RateLimiter
from varia_ingest.sources import REGISTRY
from varia_ingest.sources.calendars import Calendars
from varia_ingest.sources.sec_edgar import SecEdgar
from varia_ingest.storage import load_into_warehouse, write_table


def test_registry_declares_licenses() -> None:
    assert {"olist", "online_retail_ii", "sec_edgar", "ofgl", "ecb_fx", "calendars"} <= set(
        REGISTRY
    )
    assert REGISTRY["olist"].info.commercial_use is False


def test_rate_limiter_spaces_calls() -> None:
    limiter = RateLimiter(rate=50)
    start = time.monotonic()
    for _ in range(5):
        limiter.wait()
    assert time.monotonic() - start >= 4 / 50 * 0.9


def test_sec_requires_user_agent(tmp_path: Path) -> None:
    source = SecEdgar(Settings(data_dir=tmp_path, user_agent=None))
    with pytest.raises(RuntimeError, match="User-Agent"):
        source.fetch()


def test_calendars_and_warehouse(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path)
    tables = Calendars(settings).tables()
    holidays = tables["public_holidays"]
    assert holidays.filter(pl.col("country") == "FR").height > 100
    write_table(holidays, settings.curated_dir, "calendars", "public_holidays")
    assert load_into_warehouse(settings.warehouse_path, settings.curated_dir) == [
        "calendars__public_holidays"
    ]
