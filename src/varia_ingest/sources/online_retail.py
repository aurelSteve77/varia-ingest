"""Online Retail II (UCI): transactions of a UK retailer with prices, quantities and countries."""

from __future__ import annotations

import io
import zipfile

import polars as pl

from varia_ingest.http import PoliteClient
from varia_ingest.sources.base import Source, SourceInfo

URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"


class OnlineRetailII(Source):
    info = SourceInfo(
        name="online_retail_ii",
        description="UK online retailer transactions, 2009-2011.",
        url="https://archive.ics.uci.edu/dataset/502/online+retail+ii",
        license="CC BY 4.0 (to confirm on the dataset page)",
        commercial_use=True,
    )

    def fetch(self) -> None:
        if any(self.raw_dir.glob("*.xlsx")):
            return
        client = PoliteClient(
            self.settings.user_agent or "varia-ingest", self.settings.raw_dir / ".cache"
        )
        try:
            archive = client.get_bytes(URL)
        finally:
            client.close()
        with zipfile.ZipFile(io.BytesIO(archive)) as zf:
            zf.extractall(self.raw_dir)

    def tables(self) -> dict[str, pl.DataFrame]:
        workbook = next(self.raw_dir.glob("*.xlsx"))
        sheets = pl.read_excel(workbook, sheet_id=0)
        transactions = pl.concat(list(sheets.values()), how="vertical_relaxed")
        transactions = transactions.rename(
            {c: c.strip().lower().replace(" ", "_") for c in transactions.columns}
        )
        return {"transactions": transactions}
