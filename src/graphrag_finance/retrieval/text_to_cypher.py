from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(slots=True)
class QueryPlan:
    raw_question: str
    sector_name: str | None
    downturn_percent: float | None
    target_institution_type: str
    keywords: list[str]


_STOPWORDS = {
    "if",
    "the",
    "a",
    "an",
    "which",
    "are",
    "is",
    "at",
    "risk",
    "most",
    "what",
    "when",
    "where",
    "how",
    "to",
    "of",
    "in",
    "for",
    "and",
    "or",
    "experiences",
    "downturn",
    "weakens",
    "weakening",
    "declines",
    "decline",
    "drops",
    "drop",
    "falls",
    "fall",
    "through",
    "secondary",
    "dependencies",
}


class TextToCypherPlanner:
    def plan(self, question: str) -> QueryPlan:
        sector_name = self._extract_sector(question)
        downturn_percent = self._extract_percentage(question)
        target_type = self._extract_target(question)
        keywords = self._extract_keywords(question)

        return QueryPlan(
            raw_question=question,
            sector_name=sector_name,
            downturn_percent=downturn_percent,
            target_institution_type=target_type,
            keywords=keywords,
        )

    def _extract_sector(self, question: str) -> str | None:
        # Pattern: "If Commercial Real Estate weakens ..."
        scenario = re.search(
            r"(?:if|when)\s+([A-Za-z][A-Za-z\s\-]+?)\s+(?:sector\s+)?(?:experiences?|weakens?|declines?|drops?|falls?)\b",
            question,
            flags=re.IGNORECASE,
        )
        if scenario:
            return self._normalize_sector_phrase(scenario.group(1))

        direct = re.search(r"([A-Za-z][A-Za-z\s\-]+?)\s+sector", question, flags=re.IGNORECASE)
        if direct:
            return self._normalize_sector_phrase(direct.group(1))

        alt = re.search(r"sector\s+([A-Za-z][A-Za-z\s\-]+)", question, flags=re.IGNORECASE)
        if alt:
            return self._normalize_sector_phrase(alt.group(1))
        return None

    def _normalize_sector_phrase(self, phrase: str) -> str:
        cleaned = phrase.strip()
        cleaned = re.sub(r"^(if|when|in|on|under)\s+", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"^(the|a|an)\s+", "", cleaned, flags=re.IGNORECASE)
        return cleaned.strip()

    def _extract_percentage(self, question: str) -> float | None:
        match = re.search(r"(\d+(?:\.\d+)?)\s*%", question)
        if not match:
            return None
        try:
            return float(match.group(1))
        except ValueError:
            return None

    def _extract_target(self, question: str) -> str:
        lowered = question.lower()
        if "regional bank" in lowered or "regional banks" in lowered:
            return "RegionalBank"
        if "bank" in lowered:
            return "Bank"
        if "institution" in lowered:
            return "Institution"
        return "Institution"

    def _extract_keywords(self, question: str) -> list[str]:
        tokens = [w.strip(".,?!:;\"'()[]{}") for w in question.lower().split()]
        return [w for w in tokens if w and w not in _STOPWORDS and len(w) > 2]
