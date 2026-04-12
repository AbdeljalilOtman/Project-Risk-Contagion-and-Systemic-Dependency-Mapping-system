#!/usr/bin/env python3
"""
Ingest hybrid real financial dataset into local graph store.

This script:
1. Loads the hybrid dataset (yfinance + FRED + curated)
2. Ingests all real companies, institutions, holdings
3. Creates macro risk nodes and sector correlations
4. Uses existing RiskFactorExtractor for LLM enrichment

Execution:
  python scripts/ingest_hybrid_data.py --reset
  python scripts/ingest_hybrid_data.py --verbose
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from graphrag_finance.config import get_settings
from graphrag_finance.graph.factory import create_graph_store

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
)
logger = logging.getLogger(__name__)


class HybridDataIngestor:
    """Ingest hybrid real financial dataset into graph store."""

    def __init__(self, store, verbose: bool = False):
        self.store = store
        self.verbose = verbose
        self.stats = {
            "sectors": 0,
            "companies": 0,
            "institutions": 0,
            "holdings": 0,
            "macro_risks": 0,
            "sector_correlations": 0,
        }

    def ingest(self, dataset_path: str = "data/hybrid_volatile_dataset.json") -> dict:
        """Load and ingest hybrid dataset."""
        logger.info("=" * 70)
        logger.info("Hybrid Real Financial Data Ingestion")
        logger.info("=" * 70)

        # Load dataset
        path = Path(dataset_path)
        if not path.exists():
            raise FileNotFoundError(f"Dataset not found: {dataset_path}")

        with path.open("r", encoding="utf-8") as f:
            config = json.load(f)

        logger.info(f"\n📖 Loaded dataset: {config.get('metadata', {}).get('description')}\n")

        # Phase 1: Sectors
        self._ingest_sectors(config)

        # Phase 2: Institutions
        self._ingest_institutions(config)

        # Phase 3: Companies
        self._ingest_companies(config)

        # Phase 4: Holdings relationships
        self._ingest_holdings(config)

        # Phase 5: Macro risk factors
        self._ingest_macro_risks(config)

        # Phase 6: Sector correlations
        self._ingest_sector_correlations(config)

        logger.info("=" * 70)
        logger.info("✨ Ingestion Complete!")
        logger.info("=" * 70)
        self._print_stats()
        return self.stats

    def _ingest_sectors(self, config: dict) -> None:
        """Ingest sectors."""
        logger.info("📊 PHASE 1: Ingesting Sectors")
        for sector in config.get("sectors", []):
            self.store.upsert_sector(sector["key"], sector["name"])
            self.stats["sectors"] += 1
            if self.verbose:
                logger.info(f"  ✓ {sector['name']}")
        logger.info(f"✅ Ingested {self.stats['sectors']} sectors\n")

    def _ingest_institutions(self, config: dict) -> None:
        """Ingest institutions."""
        logger.info("🏦 PHASE 2: Ingesting Institutions")
        for inst in config.get("institutions", []):
            self.store.upsert_institution(
                key=inst["key"],
                name=inst["name"],
                institution_type=inst.get("institution_type", "Institution"),
                region=inst.get("country", ""),
            )
            self.stats["institutions"] += 1
            if self.verbose:
                logger.info(f"  ✓ {inst['name']}")
        logger.info(f"✅ Ingested {self.stats['institutions']} institutions\n")

    def _ingest_companies(self, config: dict) -> None:
        """Ingest companies with volatility metrics."""
        logger.info("🏢 PHASE 3: Ingesting Companies (Real Market Data)")
        for company in config.get("companies", []):
            self.store.upsert_company(
                key=company["key"],
                name=company["name"],
                ticker=company.get("ticker", ""),
                cik="",
            )
            self.stats["companies"] += 1
            if self.verbose:
                ticker = company.get("ticker", "?")
                volatility = company.get("volatility_score", 0)
                logger.info(f"  ✓ {ticker} ({company['name']}) - volatility: {volatility:.2f}")
        logger.info(f"✅ Ingested {self.stats['companies']} real companies\n")

    def _ingest_holdings(self, config: dict) -> None:
        """Ingest curated institutional holdings."""
        logger.info("💼 PHASE 4: Ingesting Curated Holdings")
        
        holdings = config.get("holdings", [])
        logger.info(f"  Processing {len(holdings)} holdings relationships...")
        
        for holding in holdings:
            try:
                self.store.add_invested_in(
                    institution_key=holding["institution_key"],
                    company_key=holding["company_key"],
                    value_usd=float(holding.get("value_usd", 0)),
                    filing_date=holding.get("filing_date", "2025-04-01"),
                    source_doc=holding.get("source_doc", "curated"),
                )
                self.stats["holdings"] += 1
                
                if self.verbose:
                    inst = holding["institution_name"]
                    ticker = holding["company_ticker"]
                    value = holding["value_usd"] / 1e6
                    logger.info(f"  → {inst} holds {ticker} (${value:.1f}M)")
            except Exception as e:
                logger.warning(f"  ⚠️  Failed to ingest holding: {e}")
        
        logger.info(f"✅ Ingested {self.stats['holdings']} holdings\n")

    def _ingest_macro_risks(self, config: dict) -> None:
        """Ingest macro risk factors as nodes."""
        logger.info("🌍 PHASE 5: Ingesting Macro Risk Factors (from FRED)")
        
        for risk in config.get("macro_risk_factors", []):
            # Create RiskFactor node
            self.store._upsert_node(
                label="RiskFactor",
                key=risk["key"],
                name=risk["name"],
                description=risk.get("description", ""),
                current_value=risk.get("current_value"),
                source=risk.get("source", "Economic Data"),
            )
            self.stats["macro_risks"] += 1
            
            if self.verbose:
                logger.info(f"  ✓ {risk['name']}")
        
        logger.info(f"✅ Created {self.stats['macro_risks']} macro risk nodes\n")

    def _ingest_sector_correlations(self, config: dict) -> None:
        """Ingest sector correlations as edges."""
        logger.info("🔗 PHASE 6: Ingesting Sector Correlations")
        
        correlations = config.get("sector_correlations", [])
        logger.info(f"  Processing {len(correlations)} sector correlations...")
        
        # Track unique correlations to avoid duplicates
        seen = set()
        
        for corr in correlations:
            src_key = corr["source_sector_key"]
            dst_key = corr["target_sector_key"]
            coeff = float(corr.get("coefficient", 0.5))
            
            # Create edge (both directions for bidirectional correlation)
            edge_tuple = (src_key, "CORRELATED_WITH", dst_key)
            if edge_tuple not in seen:
                try:
                    self.store.add_correlation(
                        source_sector_key=src_key,
                        target_sector_key=dst_key,
                        coefficient=coeff,
                        as_of=corr.get("as_of", "2025-04-12"),
                    )
                    self.stats["sector_correlations"] += 1
                    seen.add(edge_tuple)
                    
                    if self.verbose:
                        src_name = corr["source_sector"]
                        dst_name = corr["target_sector"]
                        logger.info(f"  → {src_name} ←→ {dst_name} (r={coeff:.2f})")
                except Exception as e:
                    logger.warning(f"  ⚠️  Failed to ingest correlation: {e}")
        
        logger.info(f"✅ Ingested {self.stats['sector_correlations']} sector correlations\n")

    def _print_stats(self) -> None:
        """Print final statistics."""
        print("\n" + "=" * 50)
        print("INGESTION STATISTICS")
        print("=" * 50)
        print(f"  Sectors:             {self.stats['sectors']}")
        print(f"  Companies (Real):    {self.stats['companies']}")
        print(f"  Institutions:        {self.stats['institutions']}")
        print(f"  Holdings:            {self.stats['holdings']}")
        print(f"  Macro Risk Factors:  {self.stats['macro_risks']}")
        print(f"  Sector Correlations: {self.stats['sector_correlations']}")
        
        total_edges = self.stats["holdings"] + self.stats["sector_correlations"]
        print(f"\n  Total Nodes:         ~{sum([self.stats[k] for k in ['sectors', 'companies', 'institutions', 'macro_risks']])}")
        print(f"  Total Edges:         {total_edges}")
        print("=" * 50)


def main():
    parser = argparse.ArgumentParser(
        description="Ingest hybrid real financial dataset"
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Reset graph before ingesting (WARNING: deletes existing data)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print detailed progress",
    )
    parser.add_argument(
        "--dataset",
        type=str,
        default="data/hybrid_volatile_dataset.json",
        help="Path to dataset file",
    )

    args = parser.parse_args()

    # Create graph store
    store = create_graph_store()

    # Reset if requested
    if args.reset:
        logger.warning("⚠️  RESETTING GRAPH - all existing data will be deleted!")
        confirm = input("Are you sure? (yes/no): ")
        if confirm.lower() != "yes":
            logger.info("Cancelled.")
            return
        store.reset_graph()
        logger.info("✅ Graph reset complete\n")

    # Ingest hybrid data
    ingestor = HybridDataIngestor(store, verbose=args.verbose)
    try:
        ingestor.ingest(dataset_path=args.dataset)
    except Exception as e:
        logger.error(f"Ingestion failed: {e}", exc_info=True)
        return 1

    logger.info("\n✨ Hybrid dataset ingested! Frontend now has real financial data.")
    logger.info("   Navigate to http://localhost:5173 to see the knowledge graph.")
    return 0


if __name__ == "__main__":
    exit(main())
