from __future__ import annotations

from typing import Protocol


class GraphStoreProtocol(Protocol):
    def close(self) -> None: ...

    def init_schema(self) -> None: ...

    def reset_graph(self) -> None: ...

    def upsert_institution(self, key: str, name: str, institution_type: str = "Bank", region: str = "") -> None: ...

    def upsert_company(self, key: str, name: str, cik: str = "", ticker: str = "") -> None: ...

    def upsert_sector(self, key: str, name: str) -> None: ...

    def upsert_risk_factor(self, key: str, name: str) -> None: ...

    def upsert_text_chunk(
        self,
        key: str,
        text: str,
        filing_date: str,
        source_doc: str,
        section: str,
        company_key: str,
    ) -> None: ...

    def add_invested_in(
        self,
        institution_key: str,
        company_key: str,
        value_usd: float,
        filing_date: str,
        source_doc: str,
    ) -> None: ...

    def add_vulnerable_to(
        self,
        company_key: str,
        risk_key: str,
        concept: str,
        confidence: float,
        filing_date: str,
        source_doc: str,
    ) -> None: ...

    def add_mentions(
        self,
        chunk_key: str,
        risk_key: str,
        confidence: float,
        filing_date: str,
        source_doc: str,
    ) -> None: ...

    def add_correlation(
        self,
        source_sector_key: str,
        target_sector_key: str,
        coefficient: float,
        as_of: str,
    ) -> None: ...

    def link_risk_to_sector(
        self,
        risk_key: str,
        sector_key: str,
        coefficient: float,
        filing_date: str,
        source_doc: str,
    ) -> None: ...

    def get_one_hop_context(self, key: str, limit: int = 30) -> list[dict]: ...

    def search_text_chunks(self, keywords: list[str], limit: int = 8) -> list[dict]: ...

    def load_projection(self) -> list[dict]: ...

    def list_institutions_meta(self) -> list[dict]: ...

    def resolve_sector_key(self, raw_sector_name: str) -> str | None: ...

    def list_sectors(self) -> list[dict]: ...

    def find_sector_to_institution_paths(
        self,
        sector_key: str,
        max_hops: int,
        limit: int = 20,
    ) -> list[dict]: ...

    def healthcheck(self) -> bool: ...
