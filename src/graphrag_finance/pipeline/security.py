from __future__ import annotations

from dataclasses import dataclass

from graphrag_finance.config import get_settings
from graphrag_finance.models import Relationship


@dataclass(slots=True)
class FilterResult:
    accepted: list[Relationship]
    rejected: list[tuple[Relationship, str]]


class RelationFilter:
    def __init__(self) -> None:
        settings = get_settings()
        self.allowed_relations = set(settings.allowed_relations)
        self.min_confidence = settings.min_relation_confidence

    def filter(self, relationships: list[Relationship]) -> FilterResult:
        accepted: list[Relationship] = []
        rejected: list[tuple[Relationship, str]] = []

        for rel in relationships:
            if rel.rel_type not in self.allowed_relations:
                rejected.append((rel, "relation_not_allowed"))
                continue
            if rel.confidence < self.min_confidence:
                rejected.append((rel, "confidence_too_low"))
                continue
            accepted.append(rel)

        return FilterResult(accepted=accepted, rejected=rejected)
