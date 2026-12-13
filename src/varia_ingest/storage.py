"""Curated storage: Parquet files plus one DuckDB warehouse that varia-env reads from."""

from __future__ import annotations

from pathlib import Path

import duckdb
import polars as pl


def write_table(df: pl.DataFrame, curated_dir: Path, source: str, table: str) -> Path:
    """Write ``df`` to ``<curated_dir>/<source>/<table>.parquet``."""
    path = curated_dir / source / f"{table}.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    df.write_parquet(path)
    return path


def load_into_warehouse(warehouse: Path, curated_dir: Path) -> list[str]:
    """(Re)create one DuckDB view per Parquet file, named ``<source>__<table>``."""
    warehouse.parent.mkdir(parents=True, exist_ok=True)
    created = []
    with duckdb.connect(str(warehouse)) as con:
        for parquet in sorted(curated_dir.glob("*/*.parquet")):
            name = f"{parquet.parent.name}__{parquet.stem}"
            path = str(parquet.resolve()).replace("'", "''")
            con.execute(f"CREATE OR REPLACE VIEW {name} AS SELECT * FROM read_parquet('{path}')")
            created.append(name)
    return created
