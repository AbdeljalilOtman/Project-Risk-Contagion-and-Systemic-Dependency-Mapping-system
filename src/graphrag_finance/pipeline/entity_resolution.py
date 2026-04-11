from __future__ import annotations

import difflib
import re

from graphrag_finance.utils.text import normalize_key


_COMPANY_SUFFIXES = {
    "inc",
    "incorporated",
    "corp",
    "corporation",
    "co",
    "company",
    "ltd",
    "limited",
    "plc",
    "llc",
}

_CONCEPT_SYNONYMS = {
    "interest rate volatility": "interest_rate_risk",
    "rate volatility": "interest_rate_risk",
    "supply chain disruption": "supply_chain_risk",
    "supply-chain disruption": "supply_chain_risk",
    "commercial real estate downturn": "cre_downturn",
    "credit tightening": "credit_tightening",
    "counterparty default": "counterparty_risk",
}


def _normalize_company(name: str) -> str:
    name = re.sub(r"[^a-zA-Z0-9\s]", " ", name.lower())
    words = [w for w in name.split() if w and w not in _COMPANY_SUFFIXES]
    return " ".join(words)


class EntityResolver:
    def resolve_company_key(self, cik: str | None, ticker: str | None, name: str) -> str:
        if cik:
            clean_cik = str(cik).strip().lstrip("0")
            if clean_cik:
                return f"cik_{clean_cik}"
        if ticker:
            clean_ticker = normalize_key(ticker)
            if clean_ticker:
                return f"ticker_{clean_ticker}"
        return f"name_{normalize_key(_normalize_company(name) or name)}"

    def resolve_risk_factor_key(self, concept: str) -> str:
        normalized = concept.lower().strip()
        canonical = _CONCEPT_SYNONYMS.get(normalized, normalized)
        return normalize_key(canonical)

    def similar(self, left: str, right: str, threshold: float = 0.87) -> bool:
        ratio = difflib.SequenceMatcher(a=left.lower(), b=right.lower()).ratio()
        return ratio >= threshold
