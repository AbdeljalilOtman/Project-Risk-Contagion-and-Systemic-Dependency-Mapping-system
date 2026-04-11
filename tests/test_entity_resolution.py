from graphrag_finance.pipeline.entity_resolution import EntityResolver


def test_company_resolution_prefers_cik() -> None:
    resolver = EntityResolver()
    key = resolver.resolve_company_key(cik="0000320193", ticker="AAPL", name="Apple Inc")
    assert key == "cik_320193"


def test_risk_factor_synonym_resolution() -> None:
    resolver = EntityResolver()
    key = resolver.resolve_risk_factor_key("Interest Rate Volatility")
    assert key == "interest_rate_risk"
