from __future__ import annotations

from typing import Any

from neo4j import GraphDatabase

from graphrag_finance.config import get_settings


class MemgraphStore:
    def __init__(self) -> None:
        settings = get_settings()
        if settings.memgraph_user:
            auth = (settings.memgraph_user, settings.memgraph_password)
            self.driver = GraphDatabase.driver(settings.memgraph_uri, auth=auth)
        else:
            self.driver = GraphDatabase.driver(settings.memgraph_uri)

    def close(self) -> None:
        self.driver.close()

    def _run(self, query: str, **params: Any) -> list[dict[str, Any]]:
        with self.driver.session() as session:
            result = session.run(query, params)
            return [record.data() for record in result]

    def init_schema(self) -> None:
        queries = [
            "CREATE INDEX ON :Institution(key)",
            "CREATE INDEX ON :Company(key)",
            "CREATE INDEX ON :Sector(key)",
            "CREATE INDEX ON :RiskFactor(key)",
            "CREATE INDEX ON :TextChunk(key)",
        ]
        for query in queries:
            try:
                self._run(query)
            except Exception:
                # Memgraph may reject duplicate index creation; safe to ignore.
                continue

    def reset_graph(self) -> None:
        self._run("MATCH (n) DETACH DELETE n")

    def upsert_institution(self, key: str, name: str, institution_type: str = "Bank", region: str = "") -> None:
        self._run(
            """
            MERGE (n:Institution {key: $key})
            SET n.name = $name,
                n.institution_type = $institution_type,
                n.region = $region
            """,
            key=key,
            name=name,
            institution_type=institution_type,
            region=region,
        )

    def upsert_company(self, key: str, name: str, cik: str = "", ticker: str = "") -> None:
        self._run(
            """
            MERGE (n:Company {key: $key})
            SET n.name = $name,
                n.cik = $cik,
                n.ticker = $ticker
            """,
            key=key,
            name=name,
            cik=cik,
            ticker=ticker,
        )

    def upsert_sector(self, key: str, name: str) -> None:
        self._run(
            """
            MERGE (n:Sector {key: $key})
            SET n.name = $name
            """,
            key=key,
            name=name,
        )

    def upsert_risk_factor(self, key: str, name: str) -> None:
        self._run(
            """
            MERGE (n:RiskFactor {key: $key})
            SET n.name = $name
            """,
            key=key,
            name=name,
        )

    def upsert_text_chunk(
        self,
        key: str,
        text: str,
        filing_date: str,
        source_doc: str,
        section: str,
        company_key: str,
    ) -> None:
        self._run(
            """
            MERGE (n:TextChunk {key: $key})
            SET n.text = $text,
                n.filing_date = $filing_date,
                n.source_doc = $source_doc,
                n.section = $section,
                n.company_key = $company_key
            """,
            key=key,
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
        self._run(
            """
            MATCH (i:Institution {key: $institution_key})
            MATCH (c:Company {key: $company_key})
            MERGE (i)-[r:INVESTED_IN]->(c)
            SET r.value_usd = $value_usd,
                r.filing_date = $filing_date,
                r.source_doc = $source_doc
            """,
            institution_key=institution_key,
            company_key=company_key,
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
        self._run(
            """
            MATCH (c:Company {key: $company_key})
            MATCH (r:RiskFactor {key: $risk_key})
            MERGE (c)-[e:VULNERABLE_TO]->(r)
            SET e.concept = $concept,
                e.confidence = $confidence,
                e.filing_date = $filing_date,
                e.source_doc = $source_doc
            """,
            company_key=company_key,
            risk_key=risk_key,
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
        self._run(
            """
            MATCH (t:TextChunk {key: $chunk_key})
            MATCH (r:RiskFactor {key: $risk_key})
            MERGE (t)-[e:MENTIONS]->(r)
            SET e.confidence = $confidence,
                e.filing_date = $filing_date,
                e.source_doc = $source_doc
            """,
            chunk_key=chunk_key,
            risk_key=risk_key,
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
        self._run(
            """
            MATCH (a:Sector {key: $source_sector_key})
            MATCH (b:Sector {key: $target_sector_key})
            MERGE (a)-[r:CORRELATED_WITH]->(b)
            SET r.coefficient = $coefficient,
                r.as_of = $as_of
            """,
            source_sector_key=source_sector_key,
            target_sector_key=target_sector_key,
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
        self._run(
            """
            MATCH (r:RiskFactor {key: $risk_key})
            MATCH (s:Sector {key: $sector_key})
            MERGE (r)-[e:CORRELATED_WITH]->(s)
            SET e.coefficient = $coefficient,
                e.filing_date = $filing_date,
                e.source_doc = $source_doc
            """,
            risk_key=risk_key,
            sector_key=sector_key,
            coefficient=coefficient,
            filing_date=filing_date,
            source_doc=source_doc,
        )

    def get_one_hop_context(self, key: str, limit: int = 30) -> list[dict[str, Any]]:
        return self._run(
            """
            MATCH (n {key: $key})-[r]-(m)
            RETURN labels(n)[0] AS node_label,
                   coalesce(n.name, n.key) AS node_name,
                   type(r) AS relation,
                   labels(m)[0] AS neighbor_label,
                   coalesce(m.name, m.key) AS neighbor_name,
                   m.key AS neighbor_key,
                   properties(r) AS rel_props
            LIMIT $limit
            """,
            key=key,
            limit=limit,
        )

    def search_text_chunks(self, keywords: list[str], limit: int = 8) -> list[dict[str, Any]]:
        if not keywords:
            return []
        where_clause = " OR ".join([f"toLower(t.text) CONTAINS $kw_{idx}" for idx, _ in enumerate(keywords)])
        params: dict[str, Any] = {"limit": limit}
        for idx, keyword in enumerate(keywords):
            params[f"kw_{idx}"] = keyword.lower()

        return self._run(
            f"""
            MATCH (t:TextChunk)
            WHERE {where_clause}
            RETURN t.key AS key,
                   t.text AS text,
                   t.source_doc AS source_doc,
                   t.filing_date AS filing_date
            LIMIT $limit
            """,
            **params,
        )

    def load_projection(self) -> list[dict[str, Any]]:
        return self._run(
            """
            MATCH (a)-[r]->(b)
            WHERE type(r) IN ['INVESTED_IN', 'VULNERABLE_TO', 'MENTIONS', 'CORRELATED_WITH']
            RETURN a.key AS src_key,
                   labels(a)[0] AS src_label,
                   coalesce(a.name, a.key) AS src_name,
                   b.key AS dst_key,
                   labels(b)[0] AS dst_label,
                   coalesce(b.name, b.key) AS dst_name,
                   type(r) AS rel_type,
                   coalesce(r.coefficient, r.confidence, r.value_usd, 1.0) AS weight
            """
        )

    def list_institutions_meta(self) -> list[dict[str, Any]]:
        return self._run(
            """
            MATCH (i:Institution)
            RETURN i.key AS key,
                   i.institution_type AS institution_type,
                   i.region AS region
            """
        )

    def resolve_sector_key(self, raw_sector_name: str) -> str | None:
        rows = self._run(
            """
            MATCH (s:Sector)
            WHERE toLower(s.name) = toLower($name) OR s.key = $name
            RETURN s.key AS key
            LIMIT 1
            """,
            name=raw_sector_name,
        )
        if rows:
            return rows[0]["key"]

        contains_rows = self._run(
            """
            MATCH (s:Sector)
            WHERE toLower(s.name) CONTAINS toLower($name)
            RETURN s.key AS key
            LIMIT 1
            """,
            name=raw_sector_name,
        )
        if contains_rows:
            return contains_rows[0]["key"]
        return None

    def list_sectors(self) -> list[dict[str, Any]]:
        return self._run(
            """
            MATCH (s:Sector)
            RETURN s.key AS key, s.name AS name
            ORDER BY s.name ASC
            """
        )

    def find_sector_to_institution_paths(
        self,
        sector_key: str,
        max_hops: int,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        capped_hops = max(1, min(6, int(max_hops)))
        return self._run(
            f"""
            MATCH p=(s:Sector {{key: $sector_key}})-[*1..{capped_hops}]-(i:Institution)
            WITH p, i
            RETURN coalesce(i.name, i.key) AS institution,
                   [n IN nodes(p) | coalesce(n.name, n.key)] AS path_nodes,
                     [r IN relationships(p) | type(r)] AS path_rels,
                   length(p) AS hops
            ORDER BY hops ASC
            LIMIT $limit
            """,
            sector_key=sector_key,
            limit=limit,
        )

    def healthcheck(self) -> bool:
        try:
            self._run("RETURN 1 AS ok")
            return True
        except Exception:
            return False
