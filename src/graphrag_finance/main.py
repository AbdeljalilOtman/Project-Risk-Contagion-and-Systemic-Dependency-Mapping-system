from __future__ import annotations

import argparse
import json
from dataclasses import asdict

from graphrag_finance.analysis.risk_contagion import RiskContagionEngine
from graphrag_finance.graph.factory import create_graph_store
from graphrag_finance.pipeline.correlation import load_sector_correlations_csv
from graphrag_finance.pipeline.ingestion import IngestionPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Lightweight GraphRAG for financial contagion mapping")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init-schema", help="Create graph indexes")
    sub.add_parser("healthcheck", help="Test active graph backend connectivity")
    sub.add_parser("reset-store", help="Delete all nodes/edges from active graph backend")
    sub.add_parser("list-sectors", help="List known sectors in graph")

    ingest_demo = sub.add_parser("ingest-demo", help="Ingest local demo dataset")
    ingest_demo.add_argument("--file", default="data/demo_dataset.json", help="Path to demo JSON")

    ingest_sec = sub.add_parser("ingest-sec", help="Ingest SEC 13F + 10-K data")
    ingest_sec.add_argument("--company-ciks", nargs="*", default=[], help="Company CIKs for 10-K ingestion")
    ingest_sec.add_argument("--manager-ciks", nargs="*", default=[], help="Manager CIKs for 13-F ingestion")
    ingest_sec.add_argument("--limit10k", type=int, default=1, help="How many recent 10-K filings per company")
    ingest_sec.add_argument("--limit13f", type=int, default=1, help="How many recent 13-F filings per manager")

    add_corr = sub.add_parser("add-correlations", help="Load sector correlation edges from CSV")
    add_corr.add_argument("--file", default="data/sector_correlations.csv", help="CSV path")

    ask = sub.add_parser("ask", help="Run a contagion query")
    ask.add_argument("--question", required=True, help="Natural-language question")

    return parser


def main() -> None:
    args = build_parser().parse_args()

    store = create_graph_store()
    try:
        if args.command == "init-schema":
            store.init_schema()
            print("Schema initialized.")
            return

        if args.command == "healthcheck":
            print("ok" if store.healthcheck() else "failed")
            return

        if args.command == "reset-store":
            store.reset_graph()
            print("Store reset.")
            return

        if args.command == "list-sectors":
            rows = store.list_sectors()
            print(json.dumps(rows, indent=2))
            return

        if args.command == "ingest-demo":
            pipeline = IngestionPipeline(store)
            result = pipeline.ingest_demo(args.file)
            print(json.dumps(result, indent=2))
            return

        if args.command == "ingest-sec":
            pipeline = IngestionPipeline(store)
            result = pipeline.ingest_sec(
                company_ciks=args.company_ciks,
                manager_ciks=args.manager_ciks,
                limit_10k=args.limit10k,
                limit_13f=args.limit13f,
            )
            print(json.dumps(result, indent=2))
            return

        if args.command == "add-correlations":
            loaded = load_sector_correlations_csv(store, args.file)
            print(json.dumps({"loaded": loaded}, indent=2))
            return

        if args.command == "ask":
            engine = RiskContagionEngine(store)
            answer = engine.analyze(args.question)
            print(json.dumps(asdict(answer), indent=2, ensure_ascii=True))
            return

    finally:
        store.close()


if __name__ == "__main__":
    main()
