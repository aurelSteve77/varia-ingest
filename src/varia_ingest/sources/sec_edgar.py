"""SEC EDGAR XBRL API: quarterly and annual financials of US listed companies.

Free JSON API on data.sec.gov, no key, but a declared User-Agent with a contact is mandatory
and requests must stay under 10 per second. Used to build the varia-real split.
"""

from __future__ import annotations

import json

import polars as pl

from varia_ingest.http import PoliteClient
from varia_ingest.sources.base import Source, SourceInfo

COMPANY_TICKERS = "https://www.sec.gov/files/company_tickers.json"
COMPANY_FACTS = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
REVENUE_CONCEPTS = (
    "Revenues",
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "SalesRevenueNet",
)


class SecEdgar(Source):
    info = SourceInfo(
        name="sec_edgar",
        description="XBRL company facts of SEC filers (10-K, 10-Q).",
        url="https://www.sec.gov/search-filings/edgar-application-programming-interfaces",
        license="US public data, SEC fair access policy",
        commercial_use=True,
    )

    tickers: tuple[str, ...] = ("AAPL", "MSFT", "KO", "PG", "NKE")

    def _client(self) -> PoliteClient:
        if not self.settings.user_agent:
            raise RuntimeError(
                "SEC EDGAR requires a User-Agent with a contact: "
                "set VARIA_USER_AGENT='Varia research you@example.com'"
            )
        return PoliteClient(
            self.settings.user_agent,
            self.settings.raw_dir / ".cache",
            rate=self.settings.max_requests_per_second,
        )

    def fetch(self) -> None:
        client = self._client()
        try:
            mapping = json.loads(client.get_bytes(COMPANY_TICKERS))
            ciks = {row["ticker"]: int(row["cik_str"]) for row in mapping.values()}
            for ticker in self.tickers:
                facts = client.get_bytes(COMPANY_FACTS.format(cik=ciks[ticker]))
                (self.raw_dir / f"{ticker}.json").write_bytes(facts)
        finally:
            client.close()

    def tables(self) -> dict[str, pl.DataFrame]:
        rows = []
        for path in sorted(self.raw_dir.glob("*.json")):
            facts = json.loads(path.read_bytes())
            gaap = facts.get("facts", {}).get("us-gaap", {})
            for concept in REVENUE_CONCEPTS:
                for unit, values in gaap.get(concept, {}).get("units", {}).items():
                    for v in values:
                        rows.append(
                            {
                                "ticker": path.stem,
                                "concept": concept,
                                "unit": unit,
                                "start": v.get("start"),
                                "end": v.get("end"),
                                "value": float(v["val"]),
                                "form": v.get("form"),
                                "fiscal_period": v.get("fp"),
                                "fiscal_year": v.get("fy"),
                                "filed": v.get("filed"),
                            }
                        )
        return {"revenue_facts": pl.DataFrame(rows)}
