from __future__ import annotations

import json
import re
from typing import Any

from graphrag_finance.config import get_settings
from graphrag_finance.graph.store_protocol import GraphStoreProtocol
from graphrag_finance.models import RiskAnswer
from graphrag_finance.retrieval.dual_level import DualLevelRetriever
from graphrag_finance.retrieval.text_to_cypher import TextToCypherPlanner
from graphrag_finance.utils.llm import OllamaClient


class RiskContagionEngine:
    def __init__(self, store: GraphStoreProtocol) -> None:
        self.store = store
        self.retriever = DualLevelRetriever(store)
        self.planner = TextToCypherPlanner()
        self.llm = OllamaClient()
        self.settings = get_settings()

    def analyze(self, question: str) -> RiskAnswer:
        plan = self.planner.plan(question)

        sector_key: str | None = None
        if plan.sector_name:
            sector_key = self.store.resolve_sector_key(plan.sector_name)
        if not sector_key:
            sector_key = self._resolve_sector_from_question(question)

        low_level = self.retriever.low_level_retrieval(sector_key, plan.keywords)
        bridges = self.retriever.high_level_bridge_institutions(top_k=7)

        ranked = []
        paths = []
        if sector_key:
            ranked = self.retriever.rank_institutions_for_sector(sector_key=sector_key, top_k=15)
            if not ranked and plan.sector_name:
                alias_sector = self._find_connected_sector_alias(plan.sector_name, exclude_key=sector_key)
                if alias_sector:
                    sector_key = alias_sector
                    low_level = self.retriever.low_level_retrieval(sector_key, plan.keywords)
                    ranked = self.retriever.rank_institutions_for_sector(sector_key=sector_key, top_k=15)
            paths = self.store.find_sector_to_institution_paths(
                sector_key=sector_key,
                max_hops=self.settings.max_hops,
                limit=20,
            )

        if plan.target_institution_type == "RegionalBank":
            ranked = [row for row in ranked if "regional" in str(row.get("institution_type", "")).lower()]

        answer = self._synthesize_answer(question, sector_key, ranked, bridges, paths, low_level["chunks"])

        return RiskAnswer(
            question=question,
            answer=answer,
            top_institutions=ranked[:10],
            bridge_institutions=bridges,
            paths=paths,
            supporting_chunks=low_level["chunks"],
        )

    def _resolve_sector_from_question(self, question: str) -> str | None:
        lowered = question.lower()
        sectors = self.store.list_sectors()

        # Prefer the longest sector-name match first to avoid partial collisions.
        sectors_sorted = sorted(sectors, key=lambda row: len(str(row.get("name", ""))), reverse=True)
        for row in sectors_sorted:
            name = str(row.get("name", "")).strip()
            key = str(row.get("key", "")).strip()
            if name and name.lower() in lowered:
                return key or self.store.resolve_sector_key(name)
            if key and key.lower().replace("_", " ") in lowered:
                return key

        return None

    def _find_connected_sector_alias(self, sector_phrase: str, exclude_key: str) -> str | None:
        tokens = self._normalize_tokens(sector_phrase)
        best_key: str | None = None
        best_score = 0.0

        for row in self.store.list_sectors():
            key = str(row.get("key", "")).strip()
            name = str(row.get("name", "")).strip()
            if not key or key == exclude_key:
                continue

            candidate_tokens = self._normalize_tokens(name or key)
            if not candidate_tokens:
                continue

            overlap = self._token_overlap(tokens, candidate_tokens)
            if overlap <= 0.0:
                continue

            ranked = self.retriever.rank_institutions_for_sector(sector_key=key, top_k=3)
            if not ranked:
                continue

            score = overlap + 0.05 * len(ranked)
            if score > best_score:
                best_score = score
                best_key = key

        return best_key

    def _normalize_tokens(self, text: str) -> set[str]:
        words = re.findall(r"[a-zA-Z]+", text.lower())
        return {w for w in words if len(w) > 2}

    def _token_overlap(self, left: set[str], right: set[str]) -> float:
        if not left or not right:
            return 0.0
        inter = len(left.intersection(right))
        union = len(left.union(right))
        return inter / union if union else 0.0

    def _synthesize_answer(
        self,
        question: str,
        sector_key: str | None,
        ranked: list[dict[str, Any]],
        bridges: list[dict[str, Any]],
        paths: list[dict[str, Any]],
        chunks: list[dict[str, Any]],
    ) -> str:
        if not sector_key:
            available = ", ".join([row["name"] for row in self.store.list_sectors()[:12]])
            return (
                "I could not map the requested sector to the graph. "
                f"Try one of the known sectors: {available}."
            )

        structured_context = {
            "sector_key": sector_key,
            "top_institutions": ranked[:5],
            "bridge_institutions": bridges[:5],
            "paths": paths[:4],
            "chunks": [
                {
                    "filing_date": c.get("filing_date"),
                    "text": str(c.get("text", ""))[:360],
                }
                for c in chunks[:4]
            ],
        }

        prompt = (
            "You are a financial risk analyst. Use only provided evidence. "
            "Provide concise and auditable conclusions with explicit causal chains.\n\n"
            f"Question: {question}\n"
            f"Evidence JSON: {json.dumps(structured_context, ensure_ascii=True)}\n\n"
            "Output format:\n"
            "1) Direct answer\n"
            "2) Top at-risk institutions and why\n"
            "3) Secondary contagion channels\n"
            "4) Data caveats"
        )

        llm_answer = self.llm.generate_text(prompt)
        if llm_answer:
            return llm_answer

        if not ranked:
            return (
                "No institution paths were found from the requested sector within the configured hop limit. "
                "Increase MAX_HOPS or ingest additional holdings and risk-factor data."
            )

        lines = [
            f"Sector analyzed: {sector_key}.",
            "Top at-risk institutions by combined closeness/bridge score:",
        ]
        for row in ranked[:5]:
            lines.append(
                f"- {row['institution_name']} (risk_score={row['risk_score']}, hops={row['distance_hops']})"
            )
        if paths:
            lines.append("Example contagion path:")
            example = paths[0]
            lines.append(
                f"- {' -> '.join(example.get('path_nodes', []))} (hops={example.get('hops', '?')})"
            )
        return "\n".join(lines)
