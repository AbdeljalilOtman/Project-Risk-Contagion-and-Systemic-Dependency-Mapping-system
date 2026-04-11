import os

import pytest

from graphrag_finance.analysis.risk_contagion import RiskContagionEngine
from graphrag_finance.config import get_settings
from graphrag_finance.graph.factory import create_graph_store
from graphrag_finance.pipeline.ingestion import IngestionPipeline


RUN_E2E = os.getenv("RUN_LIVE_SEC_E2E", "0") == "1"


pytestmark = pytest.mark.skipif(
    not RUN_E2E,
    reason="Live SEC local end-to-end test is disabled. Set RUN_LIVE_SEC_E2E=1 to run.",
)


def test_local_backend_actual_data_end_to_end(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("GRAPH_BACKEND", "local")
    monkeypatch.setenv("LOCAL_GRAPH_PATH", str(tmp_path / "e2e_graph.json"))

    # Settings are cached, so clear cache after monkeypatching env vars.
    get_settings.cache_clear()

    store = create_graph_store()
    try:
        store.reset_graph()
        store.init_schema()

        pipeline = IngestionPipeline(store)
        result = pipeline.ingest_sec(
            company_ciks=["0000320193"],
            manager_ciks=["0001067983"],
            limit_10k=1,
            limit_13f=1,
        )

        assert result["holdings"] > 0, "Expected parsed holdings from real 13F data."
        assert result["chunks"] > 0, "Expected at least one real 10-K chunk from SEC data."

        engine = RiskContagionEngine(store)
        answer = engine.analyze(
            "If the macroeconomy sector weakens, which institutions are most exposed through multi-hop dependencies?"
        )

        assert isinstance(answer.answer, str)
        assert len(answer.answer) > 20
        assert isinstance(answer.paths, list)
        assert len(answer.paths) > 0, "Expected at least one multi-hop path for linked real data."
    finally:
        store.close()
