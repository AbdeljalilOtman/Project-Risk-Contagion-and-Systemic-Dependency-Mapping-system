from __future__ import annotations

from graphrag_finance.config import get_settings
from graphrag_finance.graph.graph_store import MemgraphStore
from graphrag_finance.graph.local_graph_store import LocalGraphStore
from graphrag_finance.graph.store_protocol import GraphStoreProtocol


def create_graph_store() -> GraphStoreProtocol:
    settings = get_settings()
    backend = settings.graph_backend.lower().strip()

    if backend == "memgraph":
        return MemgraphStore()
    if backend == "local":
        return LocalGraphStore()

    raise ValueError(
        f"Unsupported GRAPH_BACKEND={settings.graph_backend!r}. Use 'local' or 'memgraph'."
    )
