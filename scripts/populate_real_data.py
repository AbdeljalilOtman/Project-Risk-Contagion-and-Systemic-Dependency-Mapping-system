#!/usr/bin/env python3
"""
Populate knowledge graph with REAL SEC EDGAR data from volatile sectors.

This script:
1. Loads curated list of real volatile companies and institutions
2. Fetches real 13-F holdings (who owns what)
3. Fetches real 10-K Item 1A risk factors
4. Uses LLM for relationship extraction (existing pipeline)
5. Upserts all into local graph store

Execution:
  python scripts/populate_real_data.py --reset
  python scripts/populate_real_data.py --verbose
"""

from __future__ import annotations

import argparse
import json
import logging
import uuid
from pathlib import Path

from graphrag_finance.config import get_settings
from graphrag_finance.graph.factory import create_graph_store
from graphrag_finance.pipeline.ingestion import IngestionPipeline
from graphrag_finance.pipeline.sec_edgar_client import SecEdgarClient
from graphrag_finance.utils.text import normalize_key


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


class RealDataPopulator:
    """Populate graph with real SEC EDGAR data."""

    def __init__(self, store, verbose: bool = False):
        self.store = store
        self.edgar = SecEdgarClient()
        self.verbose = verbose
        self.stats = {
            "sectors": 0,
            "companies": 0,
            "institutions": 0,
            "holdings": 0,
            "chunks": 0,
            "relationships": 0,
            "correlations": 0,
            "errors": [],
        }

    def populate(self, dataset_path: str = "data/real_volatile_dataset.json") -> dict:
        """Load and ingest real data."""
        logger.info("=" * 70)
        logger.info("Real SEC EDGAR Data Population Started")
        logger.info("=" * 70)

        # Load dataset
        path = Path(dataset_path)
        if not path.exists():
            raise FileNotFoundError(f"Dataset not found: {dataset_path}")

        with path.open("r", encoding="utf-8") as f:
            config = json.load(f)

        # Phase 1: Sectors
        self._populate_sectors(config)

        # Phase 2: Institutions
        self._populate_institutions(config)

        # Phase 3: Companies
        self._populate_companies(config)

        # Phase 4: 13-F Holdings
        self._populate_13f_holdings(config)

        # Phase 5: 10-K Risk Factors
        self._populate_10k_risk_factors(config)

        logger.info("=" * 70)
        logger.info("Population Complete!")
        logger.info("=" * 70)
        self._print_stats()
        return self.stats

    def _populate_sectors(self, config: dict) -> None:
        """Add all sectors to graph."""
        logger.info("\n📊 PHASE 1: Adding Sectors")
        for sector in config.get("sectors", []):
            self.store.upsert_sector(sector["key"], sector["name"])
            self.stats["sectors"] += 1
            if self.verbose:
                logger.info(f"  ✓ {sector['name']}")
        logger.info(f"✅ Added {self.stats['sectors']} sectors")

    def _populate_institutions(self, config: dict) -> None:
        """Add all institutions to graph."""
        logger.info("\n🏦 PHASE 2: Adding Institutions")
        for inst in config.get("institutions", []):
            self.store.upsert_institution(
                key=inst["key"],
                name=inst["name"],
                institution_type=inst.get("institution_type", "Institution"),
                region="",
            )
            self.stats["institutions"] += 1
            if self.verbose:
                logger.info(f"  ✓ {inst['name']} ({inst['institution_type']})")
        logger.info(f"✅ Added {self.stats['institutions']} institutions")

    def _populate_companies(self, config: dict) -> None:
        """Add all companies to graph."""
        logger.info("\n🏢 PHASE 3: Adding Companies")
        for company in config.get("companies", []):
            self.store.upsert_company(
                key=company["key"],
                name=company["name"],
                ticker=company.get("ticker", ""),
                cik=company.get("cik", ""),
            )
            self.stats["companies"] += 1
            if self.verbose:
                logger.info(f"  ✓ {company['name']} ({company['ticker']})")
        logger.info(f"✅ Added {self.stats['companies']} companies")

    def _populate_13f_holdings(self, config: dict) -> None:
        """Fetch real 13-F holdings from SEC EDGAR."""
        logger.info("\n📋 PHASE 4: Fetching Real 13-F Holdings")
        logger.info(
            "This will query SEC EDGAR for recent holdings filings...\n"
        )

        # Build company ticker → key mapping
        ticker_map = {}
        for company in config.get("companies", []):
            ticker_map[company["ticker"]] = company["key"]

        holdings_fetched = 0
        holdings_matched = 0
        institutions = config.get("institution_13f_filings", [])

        for inst_idx, inst in enumerate(institutions, 1):
            inst_key = inst["institution_key"]
            inst_cik = inst["institution_cik"]
            inst_name = inst["institution_name"]

            logger.info(f"  [{inst_idx}/{len(institutions)}] Fetching 13-F for {inst_name}...")

            try:
                # Fetch latest 2 13-F filings
                holdings = self.edgar.fetch_13f_holdings(cik=inst_cik, limit=2)
                holdings_fetched += len(holdings)
                
                if not holdings:
                    logger.info(f"    ⚠️  No holdings found for {inst_name}")
                    continue

                logger.info(f"    Found {len(holdings)} holdings entries")

                # Match holdings to our companies
                for holding in holdings:
                    if holding.ticker in ticker_map:
                        company_key = ticker_map[holding.ticker]
                        self.store.add_invested_in(
                            institution_key=inst_key,
                            company_key=company_key,
                            value_usd=holding.value_usd,
                            filing_date=holding.filing_date,
                            source_doc=f"13F-{holding.manager_cik}",
                        )
                        holdings_matched += 1
                        if self.verbose:
                            logger.info(
                                f"      → {inst_name} holds {holding.company_name} "
                                f"(${holding.value_usd/1e6:.1f}M)"
                            )

            except Exception as e:
                error_msg = f"Failed to fetch 13-F for {inst_name} (CIK {inst_cik}): {e}"
                logger.warning(f"    ⚠️  {error_msg}")
                self.stats["errors"].append(error_msg)

        self.stats["holdings"] = holdings_matched
        logger.info(
            f"✅ Ingested {holdings_matched} real holdings "
            f"(from {holdings_fetched} fetched entries)"
        )

    def _populate_10k_risk_factors(self, config: dict) -> None:
        """Fetch and ingest real 10-K Item 1A risk factors."""
        logger.info("\n📄 PHASE 5: Fetching Real 10-K Risk Factors")
        logger.info("This will query SEC EDGAR for 10-K filings...\n")

        filings = config.get("sec_filings_to_fetch", [])
        logger.info(f"Processing {len(filings)} companies...\n")

        for filing_idx, filing in enumerate(filings, 1):
            company_key = filing["company_key"]
            company_cik = filing["company_cik"]
            ticker = filing["ticker"]

            logger.info(f"  [{filing_idx}/{len(filings)}] {ticker}: Fetching 10-K...")

            try:
                # Fetch latest 10-K
                risk_docs = self.edgar.fetch_10k_risk_factors(cik=company_cik, limit=1)

                if not risk_docs:
                    logger.info(f"    ⚠️  No 10-K found for {ticker}")
                    continue

                logger.info(f"    Found 10-K Item 1A risk factors")

                # Process each risk document
                for doc in risk_docs:
                    # Chunk the risk text
                    chunks = self._chunk_text(doc.risk_text)
                    logger.info(f"    Creating {len(chunks)} text chunks...")

                    for chunk_idx, chunk_text in enumerate(chunks):
                        chunk_key = f"chunk_{uuid.uuid4().hex[:12]}"

                        # Upsert text chunk
                        self.store.upsert_text_chunk(
                            key=chunk_key,
                            text=chunk_text,
                            filing_date=doc.filing_date,
                            source_doc=f"10-K-{ticker}",
                            section="Item 1A",
                            company_key=company_key,
                        )
                        self.stats["chunks"] += 1

                        # Extract relationships using LLM (existing RiskFactorExtractor)
                        try:
                            relationships = self._extract_relationships(
                                company_key=company_key,
                                source_doc=f"10-K-{ticker}",
                                filing_date=doc.filing_date,
                                chunk_id=chunk_key,
                                chunk_text=chunk_text,
                            )
                            self.stats["relationships"] += len(relationships)
                            if self.verbose and relationships:
                                logger.info(f"      Extracted {len(relationships)} relationships")
                        except Exception as e:
                            logger.warning(f"      Failed to extract relationships: {e}")

            except Exception as e:
                error_msg = f"Failed to fetch 10-K for {ticker} (CIK {company_cik}): {e}"
                logger.warning(f"    ⚠️  {error_msg}")
                self.stats["errors"].append(error_msg)

        logger.info(
            f"✅ Ingested {self.stats['chunks']} text chunks, "
            f"extracted {self.stats['relationships']} relationships"
        )

    def _chunk_text(self, text: str, chunk_size: int = 600, overlap: int = 100) -> list[str]:
        """Simple text chunking."""
        if not text:
            return []
        
        text = text.strip()
        if len(text) < chunk_size:
            return [text]
        
        chunks = []
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            
            # Find sentence boundary near end
            if end < len(text):
                last_period = text.rfind(".", start, end)
                if last_period > start + chunk_size // 2:
                    end = last_period + 1
            
            chunks.append(text[start:end].strip())
            
            # Move start with overlap
            start = end - overlap
            if start <= 0:
                break
        
        return [c for c in chunks if c]

    def _extract_relationships(
        self,
        company_key: str,
        source_doc: str,
        filing_date: str,
        chunk_id: str,
        chunk_text: str,
    ) -> list:
        """Extract relationships using LLM."""
        # Import here to avoid circular dependencies
        from graphrag_finance.pipeline.extraction import RiskFactorExtractor
        
        extractor = RiskFactorExtractor()
        result = extractor.extract_relationships(
            company_key=company_key,
            source_doc=source_doc,
            filing_date=filing_date,
            chunk_id=chunk_id,
            chunk_text=chunk_text,
        )
        
        # Persist relationships
        for rel in result:
            self._persist_relationship(rel)
        
        return result

    def _persist_relationship(self, relationship) -> None:
        """Persist a relationship to the graph."""
        try:
            src_key = relationship.src_key
            dst_key = relationship.dst_key
            rel_type = relationship.rel_type

            # Upsert source node
            self.store._upsert_node(
                label=relationship.src_label,
                key=src_key,
                name=relationship.src_key,
            )

            # Upsert destination node
            self.store._upsert_node(
                label=relationship.dst_label,
                key=dst_key,
                name=relationship.dst_key,
            )

            # Upsert edge
            self.store._upsert_edge(
                src=src_key,
                dst=dst_key,
                rel_type=rel_type,
                confidence=relationship.confidence,
                source_doc=relationship.source_doc,
            )
        except Exception:
            # Silently skip extraction errors
            pass

    def _print_stats(self) -> None:
        """Print population statistics."""
        print("\n" + "=" * 50)
        print("FINAL STATISTICS")
        print("=" * 50)
        print(f"  Sectors:           {self.stats['sectors']}")
        print(f"  Companies:         {self.stats['companies']}")
        print(f"  Institutions:      {self.stats['institutions']}")
        print(f"  Holdings (edges):  {self.stats['holdings']}")
        print(f"  Text Chunks:       {self.stats['chunks']}")
        print(f"  Relationships:     {self.stats['relationships']}")
        print(f"  Errors:            {len(self.stats['errors'])}")
        if self.stats["errors"]:
            print("\nErrors encountered:")
            for error in self.stats["errors"]:
                print(f"  • {error}")
        print("=" * 50)


def main():
    parser = argparse.ArgumentParser(
        description="Populate knowledge graph with real SEC EDGAR financial data"
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Reset graph before populating (WARNING: deletes existing data)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print detailed progress information",
    )
    parser.add_argument(
        "--dataset",
        type=str,
        default="data/real_volatile_dataset.json",
        help="Path to dataset configuration file",
    )

    args = parser.parse_args()

    # Create graph store
    store = create_graph_store()

    # Reset if requested (IMPORTANT: User should confirm)
    if args.reset:
        logger.warning("⚠️  RESETTING GRAPH - all existing data will be deleted!")
        confirm = input("Are you sure? (yes/no): ")
        if confirm.lower() != "yes":
            logger.info("Cancelled.")
            return
        store.reset_graph()
        logger.info("✅ Graph reset complete\n")

    # Run population
    populator = RealDataPopulator(store, verbose=args.verbose)
    try:
        populator.populate(dataset_path=args.dataset)
    except Exception as e:
        logger.error(f"Population failed: {e}", exc_info=True)
        return 1

    logger.info("\n✨ Ready to serve! The frontend will now display real financial data.")
    return 0


if __name__ == "__main__":
    exit(main())
