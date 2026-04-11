from __future__ import annotations

from typing import Any

import networkx as nx

from graphrag_finance.graph.store_protocol import GraphStoreProtocol


class DualLevelRetriever:
    def __init__(self, store: GraphStoreProtocol) -> None:
        self.store = store

    def low_level_retrieval(self, entity_key: str | None, keywords: list[str]) -> dict[str, Any]:
        neighborhood: list[dict[str, Any]] = []
        if entity_key:
            neighborhood = self.store.get_one_hop_context(entity_key, limit=40)
        chunks = self.store.search_text_chunks(keywords=keywords, limit=8)
        return {
            "neighborhood": neighborhood,
            "chunks": chunks,
        }

    def high_level_bridge_institutions(self, top_k: int = 5) -> list[dict[str, Any]]:
        graph = self._build_graph()
        if graph.number_of_nodes() == 0:
            return []

        betweenness = nx.betweenness_centrality(graph, normalized=True)
        institution_scores: list[dict[str, Any]] = []

        for node_key, score in betweenness.items():
            label = graph.nodes[node_key].get("label", "")
            if label != "Institution":
                continue
            institution_scores.append(
                {
                    "institution_key": node_key,
                    "institution_name": graph.nodes[node_key].get("name", node_key),
                    "betweenness": round(float(score), 6),
                }
            )

        institution_scores.sort(key=lambda row: row["betweenness"], reverse=True)
        return institution_scores[:top_k]

    def rank_institutions_for_sector(self, sector_key: str, top_k: int = 10) -> list[dict[str, Any]]:
        graph = self._build_graph()
        if graph.number_of_nodes() == 0 or sector_key not in graph:
            return []

        undirected = graph.to_undirected()
        distances = nx.single_source_shortest_path_length(undirected, sector_key, cutoff=6)
        betweenness = nx.betweenness_centrality(undirected, normalized=True)

        rows: list[dict[str, Any]] = []
        for node_key, distance in distances.items():
            node = graph.nodes[node_key]
            if node.get("label") != "Institution":
                continue
            if distance <= 0:
                continue

            closeness_proxy = 1.0 / float(distance)
            bridge_score = float(betweenness.get(node_key, 0.0))
            combined = (0.65 * closeness_proxy) + (0.35 * bridge_score)

            rows.append(
                {
                    "institution_key": node_key,
                    "institution_name": node.get("name", node_key),
                    "distance_hops": distance,
                    "closeness_proxy": round(closeness_proxy, 6),
                    "bridge_score": round(bridge_score, 6),
                    "risk_score": round(combined, 6),
                    "institution_type": node.get("institution_type", "Unknown"),
                    "region": node.get("region", ""),
                }
            )

        rows.sort(key=lambda row: row["risk_score"], reverse=True)
        return rows[:top_k]

    def _build_graph(self) -> nx.DiGraph:
        projection = self.store.load_projection()
        graph = nx.DiGraph()

        for row in projection:
            src_key = row["src_key"]
            dst_key = row["dst_key"]
            graph.add_node(
                src_key,
                label=row.get("src_label"),
                name=row.get("src_name"),
            )
            graph.add_node(
                dst_key,
                label=row.get("dst_label"),
                name=row.get("dst_name"),
            )
            graph.add_edge(
                src_key,
                dst_key,
                rel_type=row.get("rel_type"),
                weight=float(row.get("weight", 1.0) or 1.0),
            )

        # Enrich institution node metadata in the graph for ranking output.
        institution_rows = self.store.list_institutions_meta()
        for row in institution_rows:
            key = row["key"]
            if key in graph.nodes:
                graph.nodes[key]["institution_type"] = row.get("institution_type", "Unknown")
                graph.nodes[key]["region"] = row.get("region", "")

        return graph
