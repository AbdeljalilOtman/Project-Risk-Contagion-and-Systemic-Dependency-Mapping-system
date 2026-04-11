from graphrag_finance.analysis.risk_contagion import RiskContagionEngine
from graphrag_finance.graph.factory import create_graph_store
from graphrag_finance.pipeline.ingestion import IngestionPipeline


def main() -> None:
    store = create_graph_store()
    try:
        store.init_schema()
        pipeline = IngestionPipeline(store)
        result = pipeline.ingest_demo("data/demo_dataset.json")
        print("Ingestion result:", result)

        engine = RiskContagionEngine(store)
        question = "If the automotive sector experiences a 20% downturn, which regional banks are most at risk?"
        answer = engine.analyze(question)
        print("\nQuestion:", question)
        print("\nAnswer:\n", answer.answer)
        print("\nTop Institutions:")
        for row in answer.top_institutions:
            print("-", row)
    finally:
        store.close()


if __name__ == "__main__":
    main()
