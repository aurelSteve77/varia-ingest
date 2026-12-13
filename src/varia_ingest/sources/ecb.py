"""ECB euro foreign exchange reference rates, for real FX shocks ("effet change")."""

from __future__ import annotations

import io

import polars as pl

from varia_ingest.http import PoliteClient
from varia_ingest.sources.base import Source, SourceInfo

CURRENCIES = ("USD", "GBP", "BRL", "JPY", "CHF", "CNY")
URL = (
    "https://data-api.ecb.europa.eu/service/data/EXR/D.{currency}.EUR.SP00.A"
    "?format=csvdata&startPeriod=2009-01-01"
)


class EcbFx(Source):
    info = SourceInfo(
        name="ecb_fx",
        description="Daily euro reference exchange rates.",
        url="https://data.ecb.europa.eu",
        license="ECB public data (reuse with attribution)",
        commercial_use=True,
    )

    def fetch(self) -> None:
        client = PoliteClient(
            self.settings.user_agent or "varia-ingest", self.settings.raw_dir / ".cache"
        )
        try:
            for currency in CURRENCIES:
                target = self.raw_dir / f"{currency}.csv"
                if not target.exists():
                    target.write_bytes(client.get_bytes(URL.format(currency=currency)))
        finally:
            client.close()

    def tables(self) -> dict[str, pl.DataFrame]:
        frames = []
        for path in sorted(self.raw_dir.glob("*.csv")):
            df = pl.read_csv(io.BytesIO(path.read_bytes()), try_parse_dates=True)
            frames.append(
                df.select(
                    pl.col("TIME_PERIOD").alias("date"),
                    pl.lit(path.stem).alias("currency"),
                    pl.col("OBS_VALUE").cast(pl.Float64).alias("rate_per_eur"),
                )
            )
        return {"fx_rates": pl.concat(frames)} if frames else {}
