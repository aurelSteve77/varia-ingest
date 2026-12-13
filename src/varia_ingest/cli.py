"""``varia-ingest`` command line."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from varia_ingest.config import Settings
from varia_ingest.sources import REGISTRY
from varia_ingest.storage import load_into_warehouse, write_table

app = typer.Typer(help="Download, clean and load the public data sources of Varia.")
console = Console()


@app.command("list")
def list_sources() -> None:
    """Show every source with its license."""
    table = Table("name", "license", "commercial use", "url")
    for name, cls in REGISTRY.items():
        info = cls.info
        table.add_row(name, info.license, "yes" if info.commercial_use else "no", info.url)
    console.print(table)


@app.command()
def fetch(names: list[str] = typer.Argument(None, help="Sources to fetch (default: all).")) -> None:
    """Download raw files, write curated Parquet tables and refresh the DuckDB warehouse."""
    settings = Settings()
    for name in names or list(REGISTRY):
        source = REGISTRY[name](settings)
        console.print(f"[bold]{name}[/] fetching...")
        source.fetch()
        for table_name, df in source.tables().items():
            path = write_table(df, settings.curated_dir, name, table_name)
            console.print(f"  {table_name}: {df.height:,} rows -> {path}")
    views = load_into_warehouse(settings.warehouse_path, settings.curated_dir)
    console.print(f"{len(views)} views in {settings.warehouse_path}")


if __name__ == "__main__":
    app()
