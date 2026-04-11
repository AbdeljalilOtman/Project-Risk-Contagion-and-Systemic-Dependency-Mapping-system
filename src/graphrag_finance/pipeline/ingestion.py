from __future__ import annotations

import json
import uuid
from pathlib import Path

from graphrag_finance.graph.store_protocol import GraphStoreProtocol
from graphrag_finance.models import Relationship
from graphrag_finance.pipeline.chunking import chunk_text
from graphrag_finance.pipeline.entity_resolution import EntityResolver
from graphrag_finance.pipeline.extraction import RiskFactorExtractor
from graphrag_finance.pipeline.sec_edgar_client import SecEdgarClient
from graphrag_finance.pipeline.security import RelationFilter
from graphrag_finance.utils.text import normalize_key


class IngestionPipeline:
    def __init__(self, store: GraphStoreProtocol) -> None:
        self.store = store
        self.resolver = EntityResolver()
        self.extractor = RiskFactorExtractor()
        self.relation_filter = RelationFilter()
        self.edgar = SecEdgarClient()

    def ingest_demo(self, json_path: str) -> dict[str, int]:
        path = Path(json_path)
        if not path.exists():
            raise FileNotFoundError(f"Demo dataset not found: {json_path}")

        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)

        for sector in data.get("sectors", []):
            key = normalize_key(sector)
            self.store.upsert_sector(key, sector)

        for institution in data.get("institutions", []):
            self.store.upsert_institution(
                key=institution["key"],
                name=institution["name"],
                institution_type=institution.get("institution_type", "Bank"),
                region=institution.get("region", ""),
            )

        for company in data.get("companies", []):
            self.store.upsert_company(
                key=company["key"],
                name=company["name"],
                cik=company.get("cik", ""),
                ticker=company.get("ticker", ""),
            )

        holdings_count = 0
        for holding in data.get("holdings", []):
            self.store.add_invested_in(
                institution_key=holding["institution_key"],
                company_key=holding["company_key"],
                value_usd=float(holding.get("value_usd", 0.0)),
                filing_date=holding.get("filing_date", "unknown"),
                source_doc=holding.get("source_doc", "demo"),
            )
            holdings_count += 1

        risk_count = 0
        chunk_count = 0
        for risk_doc in data.get("risk_documents", []):
            company_key = risk_doc["company_key"]
            filing_date = risk_doc.get("filing_date", "unknown")
            source_doc = risk_doc.get("source_doc", "demo")
            section = risk_doc.get("section", "Item 1A")
            text = risk_doc.get("text", "")

            for chunk in chunk_text(text):
                chunk_key = f"chunk_{uuid.uuid4().hex[:12]}"
                self.store.upsert_text_chunk(
                    key=chunk_key,
                    text=chunk,
                    filing_date=filing_date,
                    source_doc=source_doc,
                    section=section,
                    company_key=company_key,
                )
                chunk_count += 1

                extracted = self.extractor.extract_relationships(
                    company_key=company_key,
                    source_doc=source_doc,
                    filing_date=filing_date,
                    chunk_id=chunk_key,
                    chunk_text=chunk,
                )
                filtered = self.relation_filter.filter(extracted)
                for relationship in filtered.accepted:
                    self._persist_relationship(relationship)
                    risk_count += 1

        correlation_count = 0
        for corr in data.get("sector_correlations", []):
            source = corr["source_sector"]
            target = corr["target_sector"]
            source_key = normalize_key(source)
            target_key = normalize_key(target)
            self.store.upsert_sector(source_key, source)
            self.store.upsert_sector(target_key, target)
            self.store.add_correlation(
                source_sector_key=source_key,
                target_sector_key=target_key,
                coefficient=float(corr.get("coefficient", 0.0)),
                as_of=corr.get("as_of", "unknown"),
            )
            correlation_count += 1

        return {
            "institutions": len(data.get("institutions", [])),
            "companies": len(data.get("companies", [])),
            "holdings": holdings_count,
            "chunks": chunk_count,
            "relationships": risk_count,
            "correlations": correlation_count,
        }

    def ingest_sec(
        self,
        company_ciks: list[str],
        manager_ciks: list[str],
        limit_10k: int = 1,
        limit_13f: int = 1,
    ) -> dict[str, int]:
        holdings_count = 0
        chunk_count = 0
        rel_count = 0

        for manager_cik in manager_ciks:
            manager_key = self.resolver.resolve_company_key(manager_cik, None, f"Manager {manager_cik}")
            self.store.upsert_institution(manager_key, f"Manager {manager_cik}", institution_type="Manager")
            holdings = self.edgar.fetch_13f_holdings(cik=manager_cik, limit=limit_13f)
            for holding in holdings:
                company_key = self.resolver.resolve_company_key(
                    cik=holding.company_cik,
                    ticker=holding.ticker,
                    name=holding.company_name,
                )
                self.store.upsert_company(
                    key=company_key,
                    name=holding.company_name,
                    cik=holding.company_cik,
                    ticker=holding.ticker or "",
                )
                self.store.add_invested_in(
                    institution_key=manager_key,
                    company_key=company_key,
                    value_usd=holding.value_usd,
                    filing_date=holding.filing_date,
                    source_doc=holding.source_doc,
                )
                holdings_count += 1

        for company_cik in company_ciks:
            docs = self.edgar.fetch_10k_risk_factors(cik=company_cik, limit=limit_10k)
            for doc in docs:
                company_key = self.resolver.resolve_company_key(doc.company_cik, None, doc.company_name)
                self.store.upsert_company(
                    key=company_key,
                    name=doc.company_name,
                    cik=doc.company_cik,
                )

                for chunk in chunk_text(doc.risk_text):
                    chunk_key = f"chunk_{uuid.uuid4().hex[:12]}"
                    self.store.upsert_text_chunk(
                        key=chunk_key,
                        text=chunk,
                        filing_date=doc.filing_date,
                        source_doc=doc.source_doc,
                        section="Item 1A",
                        company_key=company_key,
                    )
                    chunk_count += 1

                    extracted = self.extractor.extract_relationships(
                        company_key=company_key,
                        source_doc=doc.source_doc,
                        filing_date=doc.filing_date,
                        chunk_id=chunk_key,
                        chunk_text=chunk,
                    )
                    filtered = self.relation_filter.filter(extracted)
                    for relationship in filtered.accepted:
                        self._persist_relationship(relationship)
                        rel_count += 1

        return {
            "holdings": holdings_count,
            "chunks": chunk_count,
            "relationships": rel_count,
        }

    def _persist_relationship(self, rel: Relationship) -> None:
        if rel.rel_type == "VULNERABLE_TO":
            concept = str(rel.properties.get("concept") or rel.dst_key)
            filing_date = str(rel.properties.get("filing_date") or "unknown")
            source_doc = str(rel.properties.get("source_doc") or rel.source_doc or "unknown")
            self.store.upsert_risk_factor(rel.dst_key, concept)
            self.store.add_vulnerable_to(
                company_key=rel.src_key,
                risk_key=rel.dst_key,
                concept=concept,
                confidence=rel.confidence,
                filing_date=filing_date,
                source_doc=source_doc,
            )
            return

        if rel.rel_type == "MENTIONS":
            filing_date = str(rel.properties.get("filing_date") or "unknown")
            source_doc = str(rel.properties.get("source_doc") or rel.source_doc or "unknown")
            self.store.upsert_risk_factor(rel.dst_key, rel.dst_key.replace("_", " ").title())
            self.store.add_mentions(
                chunk_key=rel.src_key,
                risk_key=rel.dst_key,
                confidence=rel.confidence,
                filing_date=filing_date,
                source_doc=source_doc,
            )
            return

        if rel.rel_type == "CORRELATED_WITH" and rel.src_label == "RiskFactor" and rel.dst_label == "Sector":
            filing_date = str(rel.properties.get("filing_date") or "unknown")
            source_doc = str(rel.properties.get("source_doc") or rel.source_doc or "unknown")
            coefficient = float(rel.properties.get("coefficient") or rel.confidence)
            self.store.upsert_risk_factor(rel.src_key, rel.src_key.replace("_", " ").title())
            self.store.upsert_sector(rel.dst_key, rel.dst_key.replace("_", " ").title())
            self.store.link_risk_to_sector(
                risk_key=rel.src_key,
                sector_key=rel.dst_key,
                coefficient=coefficient,
                filing_date=filing_date,
                source_doc=source_doc,
            )
            return
