# varia-ingest

Download and scrape the public data that grounds Varia tasks in reality.

Part of **Varia**, a project that trains small open models to explain why a KPI deviates from its
budget, with reinforcement learning inside a real agent harness. Full specification:
[varia-common/docs/SPEC.md](https://github.com/aurelSteve77/varia-common/blob/main/docs/SPEC.md).

## What it does

Varia plants causes on top of **real** public data, so that generated tasks carry real
seasonality, real price and mix dynamics and real noise. This repo fetches and curates that data.

| Source | What Varia uses it for | License |
| --- | --- | --- |
| Olist Brazilian E-Commerce | Real relational schema and ~100k orders (2016-2018) | CC BY-NC-SA 4.0, research only |
| Online Retail II (UCI) | Real price, quantity and country dynamics | CC BY 4.0 (to confirm) |
| SEC EDGAR XBRL API | Real segment revenue of listed companies, for varia-real | Public, fair access policy |
| OFGL (data.gouv.fr) | Real accounts of French local authorities | Licence Ouverte |
| ECB reference rates | Real FX shocks | Public |
| `holidays` | Real calendars, moving feasts | MIT |

Every source implements `fetch()` (idempotent download into `data/raw/`) and `tables()` (typed
Polars frames). Curated tables are written as Parquet and exposed as views in one DuckDB
warehouse read by `varia-env`.

## Layout

```text
src/varia_ingest/
├── config.py        # settings from env vars (VARIA_DATA_DIR, VARIA_USER_AGENT)
├── http.py          # polite client: User-Agent, rate limit, retries, on-disk cache
├── storage.py       # Parquet + DuckDB warehouse
├── sources/         # one module per public source
└── cli.py           # varia-ingest list | fetch
```

## Install

Requires Python 3.14 and [uv](https://docs.astral.sh/uv/). Shared models come from
[varia-common](https://github.com/aurelSteve77/varia-common) through a git source.

```bash
uv sync --all-groups
uv run pytest
```

Working on `varia-common` at the same time? Keep both clones side by side and run
`uv run --with-editable ../varia-common pytest`.

## Usage

```bash
export VARIA_USER_AGENT="Varia research you@example.com"   # required by SEC EDGAR
uv run varia-ingest list
uv run varia-ingest fetch calendars ecb_fx online_retail_ii
uv run varia-ingest fetch olist        # public Kaggle download, no account needed
```

## Status

Phase 0 done: Olist, Online Retail II, ECB rates and calendars are downloaded, curated and loaded
into DuckDB (14 views). Each sales source also produces an `orders_flat` table (one row per order
line: date, region, category, quantity, amount, currency) that `varia-env` generates tasks from:

| Source | Lines | Regions | Categories |
| --- | --- | --- | --- |
| Olist | 112,101 | 5 Brazilian macro-regions | top 10 categories + other |
| Online Retail II | 1,041,669 | 5 countries + other | 7 keyword-based families + other |

SEC EDGAR, OFGL and price indices come in phase 1.

## Development

```bash
uv run ruff format . && uv run ruff check .
uv run mypy src
uv run pytest
```

## License

MIT
