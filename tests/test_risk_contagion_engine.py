from graphrag_finance.analysis.risk_contagion import RiskContagionEngine


class SectorOnlyStore:
    def list_sectors(self):
        return [
            {"key": "automotive", "name": "Automotive"},
            {"key": "commercial_real_estate", "name": "Commercial Real Estate"},
            {"key": "real_estate", "name": "Real Estate"},
            {"key": "regional_insurance", "name": "Regional Insurance"},
        ]


def test_engine_sector_fallback_from_question_text() -> None:
    engine = RiskContagionEngine(SectorOnlyStore())

    resolved = engine._resolve_sector_from_question(
        "If Commercial Real Estate weakens, which institutions are at risk through secondary dependencies?"
    )

    assert resolved == "commercial_real_estate"


class AliasRetriever:
    def rank_institutions_for_sector(self, sector_key: str, top_k: int = 3):
        if sector_key == "commercial_real_estate":
            return []
        if sector_key == "real_estate":
            return [{"institution_name": "Test Bank", "risk_score": 0.9}]
        return []


def test_engine_selects_connected_sector_alias() -> None:
    engine = RiskContagionEngine(SectorOnlyStore())
    engine.retriever = AliasRetriever()

    alias = engine._find_connected_sector_alias(
        sector_phrase="Commercial Real Estate",
        exclude_key="commercial_real_estate",
    )

    assert alias == "real_estate"
