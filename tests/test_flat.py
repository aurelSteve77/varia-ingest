from __future__ import annotations

from datetime import datetime

import polars as pl

from varia_ingest.sources.olist import orders_flat as olist_flat
from varia_ingest.sources.online_retail import orders_flat as retail_flat


def test_olist_orders_flat_maps_regions_and_drops_cancelled() -> None:
    raw = {
        "orders": pl.DataFrame(
            {
                "order_id": ["o1", "o2"],
                "customer_id": ["c1", "c2"],
                "order_status": ["delivered", "canceled"],
                "order_purchase_timestamp": [datetime(2018, 5, 1, 10), datetime(2018, 5, 2, 11)],
            }
        ),
        "order_items": pl.DataFrame(
            {
                "order_id": ["o1", "o2"],
                "order_item_id": [1, 1],
                "product_id": ["p1", "p1"],
                "price": [99.9, 10.0],
            }
        ),
        "products": pl.DataFrame({"product_id": ["p1"], "product_category_name": ["beleza_saude"]}),
        "category_translation": pl.DataFrame(
            {
                "product_category_name": ["beleza_saude"],
                "product_category_name_english": ["health_beauty"],
            }
        ),
        "customers": pl.DataFrame({"customer_id": ["c1", "c2"], "customer_state": ["SP", "BA"]}),
    }
    flat = olist_flat(raw)
    assert flat.height == 1
    row = flat.row(0, named=True)
    assert row["region"] == "Southeast"
    assert row["category"] == "health_beauty"
    assert row["currency"] == "BRL"


def test_online_retail_orders_flat_filters_returns_and_groups() -> None:
    tx = pl.DataFrame(
        {
            "invoice": ["1", "C2", "3"],
            "description": ["RED CHRISTMAS BAG", "MUG", "BLUE MUG"],
            "quantity": [2, -1, 3],
            "invoicedate": [datetime(2011, 6, 1)] * 3,
            "price": [1.5, 2.0, 2.0],
            "country": ["France", "France", "Japan"],
        }
    )
    flat = retail_flat(tx)
    assert flat["region"].to_list() == ["France", "Other"]
    assert flat["category"].to_list() == ["christmas", "kitchen"]
    assert flat["net_amount"].to_list() == [3.0, 6.0]
