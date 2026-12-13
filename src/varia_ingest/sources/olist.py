"""Olist Brazilian E-Commerce: ~100k real orders (2016-2018), 8 to 9 related tables.

License CC BY-NC-SA 4.0: research and benchmark only, never inside a paid product.
Download requires the Kaggle CLI and an API token (``kaggle datasets download``).
"""

from __future__ import annotations

import subprocess

import polars as pl

from varia_ingest.sources.base import Source, SourceInfo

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
        subprocess.run(
            [
                "kaggle",
                "datasets",
                "download",
                "olistbr/brazilian-ecommerce",
                "--unzip",
                "-p",
                str(self.raw_dir),
            ],
            check=True,
        )

    def tables(self) -> dict[str, pl.DataFrame]:
        return {
            name: pl.read_csv(self.raw_dir / file, try_parse_dates=True)
            for name, file in TABLES.items()
        }
