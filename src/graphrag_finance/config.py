from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    sec_user_agent: str = os.getenv("SEC_USER_AGENT", "Student Project student@example.com")
    sec_base_url: str = os.getenv("SEC_BASE_URL", "https://data.sec.gov")
    sec_archives_url: str = os.getenv("SEC_ARCHIVES_URL", "https://www.sec.gov/Archives/edgar/data")

    memgraph_uri: str = os.getenv("MEMGRAPH_URI", "bolt://localhost:7687")
    memgraph_user: str = os.getenv("MEMGRAPH_USER", "")
    memgraph_password: str = os.getenv("MEMGRAPH_PASSWORD", "")

    graph_backend: str = os.getenv("GRAPH_BACKEND", "local")
    local_graph_path: str = os.getenv("LOCAL_GRAPH_PATH", "data/local_graph_store.json")

    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "phi3:mini")
    ollama_timeout_seconds: int = int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "45"))

    chunk_size: int = int(os.getenv("CHUNK_SIZE", "700"))
    chunk_overlap_ratio: float = float(os.getenv("CHUNK_OVERLAP_RATIO", "0.15"))
    max_hops: int = int(os.getenv("MAX_HOPS", "3"))
    max_context_tokens: int = int(os.getenv("MAX_CONTEXT_TOKENS", "4000"))
    min_relation_confidence: float = float(os.getenv("MIN_RELATION_CONFIDENCE", "0.55"))

    allowed_relations: tuple[str, ...] = tuple(
        rel.strip()
        for rel in os.getenv(
            "ALLOWED_RELATIONS", "INVESTED_IN,VULNERABLE_TO,MENTIONS,CORRELATED_WITH"
        ).split(",")
        if rel.strip()
    )

    data_dir: str = os.getenv("DATA_DIR", "data")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
