from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class FilingHolding:
    manager_cik: str
    manager_name: str
    company_cik: str
    company_name: str
    ticker: str | None
    value_usd: float
    filing_date: str
    source_doc: str


@dataclass(slots=True)
class RiskDocument:
    company_cik: str
    company_name: str
    filing_date: str
    source_doc: str
    risk_text: str


@dataclass(slots=True)
class TextChunk:
    chunk_id: str
    company_key: str
    filing_date: str
    source_doc: str
    section: str
    text: str


@dataclass(slots=True)
class Relationship:
    src_label: str
    src_key: str
    dst_label: str
    dst_key: str
    rel_type: str
    properties: dict[str, Any] = field(default_factory=dict)
    confidence: float = 1.0
    source_doc: str = ""


@dataclass(slots=True)
class RiskExtraction:
    company_key: str
    relationships: list[Relationship]


@dataclass(slots=True)
class RiskAnswer:
    question: str
    answer: str
    top_institutions: list[dict[str, Any]]
    bridge_institutions: list[dict[str, Any]]
    paths: list[dict[str, Any]]
    supporting_chunks: list[dict[str, Any]]
