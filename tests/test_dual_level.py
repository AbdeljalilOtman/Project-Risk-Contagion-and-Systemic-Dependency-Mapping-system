from graphrag_finance.retrieval.dual_level import DualLevelRetriever


class FakeStore:
    def get_one_hop_context(self, key: str, limit: int = 40):
        return [{"node_name": "Automotive", "relation": "CORRELATED_WITH", "neighbor_name": "Industrial"}]

    def search_text_chunks(self, keywords, limit=8):
        return [{"key": "chunk_1", "text": "supply chain disruption"}]

    def load_projection(self):
        return [
            {
                "src_key": "sector_automotive",
                "src_label": "Sector",
                "src_name": "Automotive",
                "dst_key": "risk_supply_chain",
                "dst_label": "RiskFactor",
                "dst_name": "Supply Chain Disruption",
                "rel_type": "CORRELATED_WITH",
                "weight": 0.8,
            },
            {
                "src_key": "risk_supply_chain",
                "src_label": "RiskFactor",
                "src_name": "Supply Chain Disruption",
                "dst_key": "company_a",
                "dst_label": "Company",
                "dst_name": "Autoparts United",
                "rel_type": "VULNERABLE_TO",
                "weight": 0.7,
            },
            {
                "src_key": "company_a",
                "src_label": "Company",
                "src_name": "Autoparts United",
                "dst_key": "inst_bank_1",
                "dst_label": "Institution",
                "dst_name": "North Valley Regional Bank",
                "rel_type": "INVESTED_IN",
                "weight": 1.0,
            },
        ]

    def _run(self, query: str, **params):
        return [{"key": "inst_bank_1", "institution_type": "RegionalBank", "region": "US Midwest"}]

    def list_institutions_meta(self):
        return [{"key": "inst_bank_1", "institution_type": "RegionalBank", "region": "US Midwest"}]


def test_dual_level_returns_ranked_institutions() -> None:
    retriever = DualLevelRetriever(FakeStore())
    ranked = retriever.rank_institutions_for_sector("sector_automotive", top_k=5)

    assert ranked
    assert ranked[0]["institution_name"] == "North Valley Regional Bank"
