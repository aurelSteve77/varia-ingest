"""Online Retail II (UCI): transactions of a UK retailer with prices, quantities and countries."""

from __future__ import annotations

import io
import zipfile

import polars as pl

from varia_ingest.http import PoliteClient
from varia_ingest.sources.base import Source, SourceInfo

URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
COUNTRIES = ("United Kingdom", "EIRE", "Germany", "France", "Netherlands")
# Keyword-based product families: the dataset has no category column.
FAMILIES = {
    "christmas": ["CHRISTMAS", "XMAS"],
    "bags": ["BAG"],
    "lighting": ["LIGHT", "LANTERN", "CANDLE", "T-LIGHT"],
    "kitchen": ["MUG", "CUP", "PLATE", "BOWL", "CAKE", "LUNCH", "TEA", "JAR"],
    "stationery": ["CARD", "WRAP", "PAPER", "NOTEBOOK", "PEN"],
    "decor": ["SIGN", "FRAME", "HEART", "HANGING", "DECORATION"],
    "storage": ["BOX", "TIN", "BASKET"],
}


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
        return {"transactions": transactions, "orders_flat": orders_flat(transactions)}


def _family(description: pl.Expr) -> pl.Expr:
    expr: pl.Expr = pl.lit("other")
    for family, keywords in reversed(list(FAMILIES.items())):
        expr = (
            pl.when(description.str.contains("|".join(keywords)))
            .then(pl.lit(family))
            .otherwise(expr)
        )
    return expr


def orders_flat(transactions: pl.DataFrame) -> pl.DataFrame:
    """One row per invoice line: date, country group, product family, quantity, amount (GBP)."""
    description = pl.col("description").cast(pl.String).fill_null("").str.to_uppercase()
    return (
        transactions.filter(
            (pl.col("quantity") > 0)
            & (pl.col("price") > 0)
            & ~pl.col("invoice").cast(pl.String).str.starts_with("C")
        )
        .with_row_index("line")
        .select(
            (pl.col("invoice").cast(pl.String) + "-" + pl.col("line").cast(pl.String)).alias(
                "order_id"
            ),
            pl.col("invoicedate").dt.date().alias("order_date"),
            pl.when(pl.col("country").is_in(COUNTRIES))
            .then(pl.col("country"))
            .otherwise(pl.lit("Other"))
            .alias("region"),
            _family(description).alias("category"),
            pl.col("quantity").cast(pl.Float64),
            (pl.col("quantity") * pl.col("price")).cast(pl.Float64).alias("net_amount"),
            pl.lit("GBP").alias("currency"),
        )
    )
