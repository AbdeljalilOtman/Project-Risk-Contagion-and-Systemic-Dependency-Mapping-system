from __future__ import annotations

import json
from typing import Any

from graphrag_finance.models import Relationship
from graphrag_finance.pipeline.entity_resolution import EntityResolver
from graphrag_finance.utils.llm import OllamaClient
from graphrag_finance.utils.text import normalize_key


_HEURISTIC_KEYWORDS: dict[str, tuple[str, str, float]] = {
    "interest rate": ("Interest Rate Volatility", "Macroeconomy", 0.72),
    "inflation": ("Inflation Pressure", "Macroeconomy", 0.68),
    "commercial real estate": ("Commercial Real Estate Downturn", "Real Estate", 0.80),
    "credit loss": ("Credit Quality Deterioration", "Credit Markets", 0.74),
    "supply chain": ("Supply Chain Disruption", "Industrial", 0.70),
    "counterparty": ("Counterparty Default", "Financial Services", 0.77),
    "regulation": ("Regulatory Compliance Change", "Regulatory", 0.64),
}


class RiskFactorExtractor:
    def __init__(self) -> None:
        self.llm = OllamaClient()
        self.resolver = EntityResolver()

    def extract_relationships(
        self,
        company_key: str,
        source_doc: str,
        filing_date: str,
        chunk_id: str,
        chunk_text: str,
    ) -> list[Relationship]:
        llm_relations = self._extract_with_llm(
            company_key=company_key,
            source_doc=source_doc,
            filing_date=filing_date,
            chunk_id=chunk_id,
            chunk_text=chunk_text,
        )
        if llm_relations:
            return llm_relations
        return self._extract_with_heuristics(
            company_key=company_key,
            source_doc=source_doc,
            filing_date=filing_date,
            chunk_id=chunk_id,
            chunk_text=chunk_text,
        )

    def _extract_with_llm(
        self,
        company_key: str,
        source_doc: str,
        filing_date: str,
        chunk_id: str,
        chunk_text: str,
    ) -> list[Relationship]:
        prompt = f"""
You are extracting risk factors from a 10-K Item 1A chunk.
Return ONLY valid JSON with this schema:
{{
  "risk_factors": [
    {{"concept": "...", "sector": "...", "confidence": 0.0 to 1.0}}
  ]
}}

Rules:
- Emit at most 5 risk factors.
- Confidence must be >= 0 and <= 1.
- If no useful risk factors exist, return an empty list.

Text:
{chunk_text}
""".strip()

        parsed = self.llm.generate_json(prompt)
        if not parsed:
            return []

        factors = parsed.get("risk_factors", [])
        if not isinstance(factors, list):
            return []

        output: list[Relationship] = []
        for factor in factors[:5]:
            if not isinstance(factor, dict):
                continue
            concept = str(factor.get("concept", "")).strip()
            sector = str(factor.get("sector", "")).strip() or "Unknown"
            confidence = float(factor.get("confidence", 0.0) or 0.0)
            if not concept:
                continue

            risk_key = self.resolver.resolve_risk_factor_key(concept)
            sector_key = normalize_key(sector)

            output.append(
                Relationship(
                    src_label="Company",
                    src_key=company_key,
                    dst_label="RiskFactor",
                    dst_key=risk_key,
                    rel_type="VULNERABLE_TO",
                    properties={
                        "concept": concept,
                        "filing_date": filing_date,
                        "source_doc": source_doc,
                    },
                    confidence=max(0.0, min(1.0, confidence)),
                    source_doc=source_doc,
                )
            )
            output.append(
                Relationship(
                    src_label="TextChunk",
                    src_key=chunk_id,
                    dst_label="RiskFactor",
                    dst_key=risk_key,
                    rel_type="MENTIONS",
                    properties={
                        "filing_date": filing_date,
                        "source_doc": source_doc,
                    },
                    confidence=max(0.0, min(1.0, confidence)),
                    source_doc=source_doc,
                )
            )
            output.append(
                Relationship(
                    src_label="RiskFactor",
                    src_key=risk_key,
                    dst_label="Sector",
                    dst_key=sector_key,
                    rel_type="CORRELATED_WITH",
                    properties={
                        "coefficient": round(0.25 + (0.5 * confidence), 3),
                        "filing_date": filing_date,
                        "source_doc": source_doc,
                    },
                    confidence=max(0.0, min(1.0, confidence)),
                    source_doc=source_doc,
                )
            )

        return output

    def _extract_with_heuristics(
        self,
        company_key: str,
        source_doc: str,
        filing_date: str,
        chunk_id: str,
        chunk_text: str,
    ) -> list[Relationship]:
        lowered = chunk_text.lower()
        output: list[Relationship] = []

        for needle, (concept, sector, confidence) in _HEURISTIC_KEYWORDS.items():
            if needle not in lowered:
                continue
            risk_key = self.resolver.resolve_risk_factor_key(concept)
            sector_key = normalize_key(sector)

            output.append(
                Relationship(
                    src_label="Company",
                    src_key=company_key,
                    dst_label="RiskFactor",
                    dst_key=risk_key,
                    rel_type="VULNERABLE_TO",
                    properties={
                        "concept": concept,
                        "filing_date": filing_date,
                        "source_doc": source_doc,
                    },
                    confidence=confidence,
                    source_doc=source_doc,
                )
            )
            output.append(
                Relationship(
                    src_label="TextChunk",
                    src_key=chunk_id,
                    dst_label="RiskFactor",
                    dst_key=risk_key,
                    rel_type="MENTIONS",
                    properties={
                        "filing_date": filing_date,
                        "source_doc": source_doc,
                    },
                    confidence=confidence,
                    source_doc=source_doc,
                )
            )
            output.append(
                Relationship(
                    src_label="RiskFactor",
                    src_key=risk_key,
                    dst_label="Sector",
                    dst_key=sector_key,
                    rel_type="CORRELATED_WITH",
                    properties={
                        "coefficient": round(0.25 + (0.5 * confidence), 3),
                        "filing_date": filing_date,
                        "source_doc": source_doc,
                    },
                    confidence=confidence,
                    source_doc=source_doc,
                )
            )

        return output
