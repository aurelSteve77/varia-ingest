"""Olist Brazilian E-Commerce: ~100k real orders (2016-2018), 8 to 9 related tables.

License CC BY-NC-SA 4.0: research and benchmark only, never inside a paid product.
Downloaded from Kaggle's public download endpoint (no account needed).
"""

from __future__ import annotations

import io
import zipfile

import polars as pl

from varia_ingest.http import PoliteClient
from varia_ingest.sources.base import Source, SourceInfo

DOWNLOAD_URL = "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce"

TABLES = {
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

# Brazilian states grouped into the five official macro-regions.
MACRO_REGIONS = {
    "North": ["AC", "AP", "AM", "PA", "RO", "RR", "TO"],
    "Northeast": ["AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"],
    "Central-West": ["DF", "GO", "MT", "MS"],
    "Southeast": ["ES", "MG", "RJ", "SP"],
    "South": ["PR", "RS", "SC"],
}
STATE_TO_REGION = {state: region for region, states in MACRO_REGIONS.items() for state in states}
TOP_CATEGORIES = 10
EXCLUDED_STATUSES = ("canceled", "unavailable")


class Olist(Source):
    info = SourceInfo(
        name="olist",
        description="Brazilian e-commerce marketplace orders, 2016-2018.",
        url="https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce",
        license="CC BY-NC-SA 4.0",
        commercial_use=False,
    )

    def fetch(self) -> None:
        if (self.raw_dir / TABLES["orders"]).exists():
            return
        client = PoliteClient(
            self.settings.user_agent or "varia-ingest", self.settings.raw_dir / ".cache"
        )
        try:
            archive = client.get_bytes(DOWNLOAD_URL)
        finally:
            client.close()
        with zipfile.ZipFile(io.BytesIO(archive)) as zf:
            zf.extractall(self.raw_dir)

    def tables(self) -> dict[str, pl.DataFrame]:
        raw = {
            name: pl.read_csv(self.raw_dir / file, try_parse_dates=True, infer_schema_length=10_000)
            for name, file in TABLES.items()
        }
        raw["orders_flat"] = orders_flat(raw)
        return raw


def orders_flat(raw: dict[str, pl.DataFrame]) -> pl.DataFrame:
    """One row per order item: date, macro-region, category, quantity, net amount (BRL).

    Categories outside the top 10 by revenue are grouped as ``other``.
    """
    items = (
        raw["order_items"]
        .join(raw["orders"], on="order_id")
        .filter(~pl.col("order_status").is_in(EXCLUDED_STATUSES))
        .join(raw["products"].select("product_id", "product_category_name"), on="product_id")
        .join(raw["category_translation"], on="product_category_name", how="left")
        .join(raw["customers"].select("customer_id", "customer_state"), on="customer_id")
        .select(
            (pl.col("order_id") + "-" + pl.col("order_item_id").cast(pl.String)).alias("order_id"),
            pl.col("order_purchase_timestamp").dt.date().alias("order_date"),
            pl.col("customer_state").replace_strict(STATE_TO_REGION).alias("region"),
            pl.col("product_category_name_english").fill_null("unknown").alias("category"),
            pl.lit(1.0).alias("quantity"),
            pl.col("price").cast(pl.Float64).alias("net_amount"),
            pl.lit("BRL").alias("currency"),
        )
    )
    top = (
        items.group_by("category")
        .agg(pl.col("net_amount").sum())
        .sort("net_amount", descending=True)
        .head(TOP_CATEGORIES)["category"]
    )
    return items.with_columns(
        pl.when(pl.col("category").is_in(top.implode()))
        .then(pl.col("category"))
        .otherwise(pl.lit("other"))
        .alias("category")
    )
