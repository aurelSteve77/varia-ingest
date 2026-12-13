"""OFGL: real accounts of French local authorities (communes, groupements, departments, regions).

Open licence (Licence Ouverte). Downloaded from data.gouv.fr. Open question from the spec:
check whether voted budgets are published next to the realised accounts.
"""

from __future__ import annotations

import polars as pl

from varia_ingest.http import PoliteClient
from varia_ingest.sources.base import Source, SourceInfo

DATASET_PAGE = "https://www.data.gouv.fr/datasets/comptes-consolides-des-communes-2018-2025"
DATASET_API = "https://www.data.gouv.fr/api/1/datasets/comptes-consolides-des-communes-2018-2025/"


class Ofgl(Source):
    info = SourceInfo(
        name="ofgl",
        description="Consolidated accounts of French communes, 2018-2025 (OFGL aggregates).",
        url=DATASET_PAGE,
        license="Licence Ouverte / Open Licence",
        commercial_use=True,
    )

    def fetch(self) -> None:
        import json

        client = PoliteClient(
            self.settings.user_agent or "varia-ingest", self.settings.raw_dir / ".cache"
        )
        try:
            meta = json.loads(client.get_bytes(DATASET_API))
            for resource in meta.get("resources", []):
                if resource.get("format", "").lower() == "csv":
                    target = self.raw_dir / f"{resource['id']}.csv"
                    if not target.exists():
                        target.write_bytes(client.get_bytes(resource["url"]))
        finally:
            client.close()

    def tables(self) -> dict[str, pl.DataFrame]:
        frames = [
            pl.read_csv(p, separator=";", infer_schema_length=10_000, ignore_errors=True)
            for p in sorted(self.raw_dir.glob("*.csv"))
        ]
        if not frames:
            return {}
        return {"communes_accounts": pl.concat(frames, how="diagonal_relaxed")}
