"""Registry of public data sources."""

from __future__ import annotations

from varia_ingest.sources.base import Source, SourceInfo
from varia_ingest.sources.calendars import Calendars
from varia_ingest.sources.ecb import EcbFx
from varia_ingest.sources.ofgl import Ofgl
from varia_ingest.sources.olist import Olist
from varia_ingest.sources.online_retail import OnlineRetailII
from varia_ingest.sources.sec_edgar import SecEdgar

REGISTRY: dict[str, type[Source]] = {
    cls.info.name: cls for cls in (Olist, OnlineRetailII, SecEdgar, Ofgl, EcbFx, Calendars)
}

__all__ = ["REGISTRY", "Source", "SourceInfo"]
