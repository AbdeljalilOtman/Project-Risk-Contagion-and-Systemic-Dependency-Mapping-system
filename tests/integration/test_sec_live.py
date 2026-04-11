import os

import pytest

from graphrag_finance.pipeline.sec_edgar_client import SecEdgarClient


RUN_LIVE = os.getenv("RUN_LIVE_SEC_TESTS", "0") == "1"


pytestmark = pytest.mark.skipif(
    not RUN_LIVE,
    reason="Live SEC tests are disabled. Set RUN_LIVE_SEC_TESTS=1 to run.",
)


def test_live_10k_listing_for_apple() -> None:
    client = SecEdgarClient()
    filings = client.list_recent_filings(cik="0000320193", form_prefix="10-K", limit=1)

    assert filings, "Expected at least one 10-K filing for Apple CIK."
    row = filings[0]
    assert row["form"].startswith("10-K")
    assert row["accession"]
    assert row["primary_document"]


def test_live_10k_risk_factor_extraction_for_apple() -> None:
    client = SecEdgarClient()
    docs = client.fetch_10k_risk_factors(cik="0000320193", limit=1)

    assert docs, "Expected at least one parsed risk-factor document for Apple CIK."
    doc = docs[0]
    assert doc.source_doc.startswith("https://")
    assert len(doc.risk_text) > 200


def test_live_13f_listing_for_berkshire() -> None:
    client = SecEdgarClient()
    filings = client.list_recent_filings(cik="0001067983", form_prefix="13F-HR", limit=1)

    assert filings, "Expected at least one 13F-HR filing for manager CIK 0001067983."
    row = filings[0]
    assert row["form"].startswith("13F-HR")
    assert row["accession"]
    assert row["primary_document"]
