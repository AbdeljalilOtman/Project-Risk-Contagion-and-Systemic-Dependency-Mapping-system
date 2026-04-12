from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import networkx as nx

from graphrag_finance.config import get_settings


class LocalGraphStore:
    """File-backed graph store for fully local, no-Docker execution."""

    def __init__(self) -> None:
        settings = get_settings()
        self.path = Path(settings.local_graph_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

        self.nodes: dict[str, dict[str, Any]] = {}
        self.edges: list[dict[str, Any]] = []
        self._edge_index: dict[tuple[str, str, str], int] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            self._save()
            return

        with self.path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)

        self.nodes = {str(k): v for k, v in data.get("nodes", {}).items()}
        self.edges = list(data.get("edges", []))
        self._rebuild_edge_index()

    def _save(self) -> None:
        payload = {
            "nodes": self.nodes,
            "edges": self.edges,
        }
        with self.path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=True, indent=2)

    def _rebuild_edge_index(self) -> None:
        self._edge_index = {}
        for idx, edge in enumerate(self.edges):
            key = (edge["src"], edge["rel_type"], edge["dst"])
            self._edge_index[key] = idx

    def _upsert_node(self, label: str, key: str, **props: Any) -> None:
        current = self.nodes.get(key, {"key": key, "label": label})
        current["key"] = key
        current["label"] = label
        current.update(props)
        self.nodes[key] = current
        self._save()

    def _upsert_edge(self, src: str, dst: str, rel_type: str, **props: Any) -> None:
        edge_key = (src, rel_type, dst)
        edge = {
            "src": src,
            "dst": dst,
            "rel_type": rel_type,
            "props": props,
        }
        if edge_key in self._edge_index:
            self.edges[self._edge_index[edge_key]] = edge
        else:
            self._edge_index[edge_key] = len(self.edges)
            self.edges.append(edge)
        self._save()

    def close(self) -> None:
        self._save()

    def init_schema(self) -> None:
        # Local store is schemaless but we keep this command for API compatibility.
        self._save()

    def reset_graph(self) -> None:
        self.nodes = {}
        self.edges = []
        self._edge_index = {}
        self._save()

    def upsert_institution(self, key: str, name: str, institution_type: str = "Bank", region: str = "") -> None:
        self._upsert_node(
            "Institution",
            key,
            name=name,
            institution_type=institution_type,
            region=region,
        )

    def upsert_company(self, key: str, name: str, cik: str = "", ticker: str = "") -> None:
        self._upsert_node("Company", key, name=name, cik=cik, ticker=ticker)

    def upsert_sector(self, key: str, name: str) -> None:
        self._upsert_node("Sector", key, name=name)

    def upsert_risk_factor(self, key: str, name: str) -> None:
        self._upsert_node("RiskFactor", key, name=name)

    def upsert_text_chunk(
        self,
        key: str,
        text: str,
        filing_date: str,
        source_doc: str,
        section: str,
        company_key: str,
    ) -> None:
        self._upsert_node(
            "TextChunk",
            key,
            text=text,
            filing_date=filing_date,
            source_doc=source_doc,
            section=section,
            company_key=company_key,
        )

    def add_invested_in(
        self,
        institution_key: str,
        company_key: str,
        value_usd: float,
        filing_date: str,
        source_doc: str,
    ) -> None:
        self._upsert_edge(
            institution_key,
            company_key,
            "INVESTED_IN",
            value_usd=value_usd,
            filing_date=filing_date,
            source_doc=source_doc,
        )

    def add_vulnerable_to(
        self,
        company_key: str,
        risk_key: str,
        concept: str,
        confidence: float,
        filing_date: str,
        source_doc: str,
    ) -> None:
        self._upsert_edge(
            company_key,
            risk_key,
            "VULNERABLE_TO",
            concept=concept,
            confidence=confidence,
            filing_date=filing_date,
            source_doc=source_doc,
        )

    def add_mentions(
        self,
        chunk_key: str,
        risk_key: str,
        confidence: float,
        filing_date: str,
        source_doc: str,
    ) -> None:
        self._upsert_edge(
            chunk_key,
            risk_key,
            "MENTIONS",
            confidence=confidence,
            filing_date=filing_date,
            source_doc=source_doc,
        )

    def add_correlation(
        self,
        source_sector_key: str,
        target_sector_key: str,
        coefficient: float,
        as_of: str,
    ) -> None:
        self._upsert_edge(
            source_sector_key,
            target_sector_key,
            "CORRELATED_WITH",
            coefficient=coefficient,
            as_of=as_of,
        )

    def link_risk_to_sector(
        self,
        risk_key: str,
        sector_key: str,
        coefficient: float,
        filing_date: str,
        source_doc: str,
    ) -> None:
        self._upsert_edge(
            risk_key,
            sector_key,
            "CORRELATED_WITH",
            coefficient=coefficient,
            filing_date=filing_date,
            source_doc=source_doc,
        )

    def get_one_hop_context(self, key: str, limit: int = 30) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        root = self.nodes.get(key)
        if not root:
            return rows

        for edge in self.edges:
            if edge["src"] == key:
                neighbor_key = edge["dst"]
            elif edge["dst"] == key:
                neighbor_key = edge["src"]
            else:
                continue

            neighbor = self.nodes.get(neighbor_key, {"key": neighbor_key, "label": "Unknown"})
            rows.append(
                {
                    "node_label": root.get("label", "Unknown"),
                    "node_name": root.get("name", root.get("key", key)),
                    "relation": edge["rel_type"],
                    "neighbor_label": neighbor.get("label", "Unknown"),
                    "neighbor_name": neighbor.get("name", neighbor.get("key", neighbor_key)),
                    "neighbor_key": neighbor_key,
                    "rel_props": edge.get("props", {}),
                }
            )
            if len(rows) >= limit:
                break

        return rows

    def search_text_chunks(self, keywords: list[str], limit: int = 8) -> list[dict[str, Any]]:
        if not keywords:
            return []

        lowered = [k.lower() for k in keywords]
        rows: list[dict[str, Any]] = []
        for node in self.nodes.values():
            if node.get("label") != "TextChunk":
                continue
            text = str(node.get("text", ""))
            text_lower = text.lower()
            if not any(keyword in text_lower for keyword in lowered):
                continue
            rows.append(
                {
                    "key": node.get("key", ""),
                    "text": text,
                    "source_doc": node.get("source_doc", ""),
                    "filing_date": node.get("filing_date", ""),
                }
            )
            if len(rows) >= limit:
                break

        return rows

    def load_projection(self) -> list[dict[str, Any]]:
        allowed = {"INVESTED_IN", "VULNERABLE_TO", "MENTIONS", "CORRELATED_WITH"}
        rows: list[dict[str, Any]] = []
        for edge in self.edges:
            if edge["rel_type"] not in allowed:
                continue
            src = self.nodes.get(edge["src"], {"key": edge["src"], "label": "Unknown"})
            dst = self.nodes.get(edge["dst"], {"key": edge["dst"], "label": "Unknown"})
            props = edge.get("props", {})
            weight = props.get("coefficient", props.get("confidence", props.get("value_usd", 1.0)))
            rows.append(
                {
                    "src_key": src.get("key"),
                    "src_label": src.get("label"),
                    "src_name": src.get("name", src.get("key")),
                    "dst_key": dst.get("key"),
                    "dst_label": dst.get("label"),
                    "dst_name": dst.get("name", dst.get("key")),
                    "rel_type": edge["rel_type"],
                    "weight": weight,
                }
            )
        return rows

    def list_institutions_meta(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for node in self.nodes.values():
            if node.get("label") != "Institution":
                continue
            rows.append(
                {
                    "key": node.get("key", ""),
                    "institution_type": node.get("institution_type", "Unknown"),
                    "region": node.get("region", ""),
                }
            )
        return rows

    def resolve_sector_key(self, raw_sector_name: str) -> str | None:
        """
        Resolve a user-provided sector name to a sector key in the graph.
        Supports aliases (e.g., 'technology' → 'industrial', 'crypto' → 'financial_services').
        """
        from graphrag_finance.sector_alias_mapper import resolve_sector
        
        needle = raw_sector_name.lower().strip()
        
        # Try alias mapper first (handles user-friendly names like "technology", "crypto")
        try:
            aliased_sectors = resolve_sector(raw_sector_name)
            if aliased_sectors:
                # Return the first alias match (usually only one)
                for sector_key in aliased_sectors:
                    if sector_key in self.nodes or any(
                        node.get("key") == sector_key for node in self.nodes.values()
                    ):
                        return sector_key
        except Exception:
            pass  # Fall through to direct matching
        
        # Direct key match
        for node in self.nodes.values():
            if node.get("label") != "Sector":
                continue
            if node.get("key", "").lower() == needle:
                return node.get("key")
            if str(node.get("name", "")).lower() == needle:
                return node.get("key")

        # Partial name match (fallback)
        for node in self.nodes.values():
            if node.get("label") != "Sector":
                continue
            if needle in str(node.get("name", "")).lower():
                return node.get("key")
        return None

    def list_sectors(self) -> list[dict[str, Any]]:
        rows = [
            {"key": node.get("key", ""), "name": node.get("name", "")}
            for node in self.nodes.values()
            if node.get("label") == "Sector"
        ]
        rows.sort(key=lambda row: str(row["name"]).lower())
        return rows

    def find_sector_to_institution_paths(
        self,
        sector_key: str,
        max_hops: int,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        graph = nx.Graph()
        for row in self.load_projection():
            graph.add_node(row["src_key"], name=row["src_name"], label=row["src_label"])
            graph.add_node(row["dst_key"], name=row["dst_name"], label=row["dst_label"])
            if not graph.has_edge(row["src_key"], row["dst_key"]):
                graph.add_edge(row["src_key"], row["dst_key"], rel_type=row.get("rel_type", "RELATED"))

        if sector_key not in graph:
            return []

        output: list[dict[str, Any]] = []
        for node_key, data in graph.nodes(data=True):
            if data.get("label") != "Institution":
                continue
            try:
                path = nx.shortest_path(graph, source=sector_key, target=node_key)
            except nx.NetworkXNoPath:
                continue
            hops = len(path) - 1
            if hops < 1 or hops > max_hops:
                continue

            path_rels: list[str] = []
            for left, right in zip(path, path[1:]):
                rel = graph.edges[left, right].get("rel_type", "RELATED")
                path_rels.append(rel)

            path_nodes = [graph.nodes[n].get("name", n) for n in path]
            output.append(
                {
                    "institution": graph.nodes[node_key].get("name", node_key),
                    "path_nodes": path_nodes,
                    "path_rels": path_rels,
                    "hops": hops,
                }
            )

        output.sort(key=lambda row: row["hops"])
        return output[:limit]

    def healthcheck(self) -> bool:
        return True
