# Implementation Reasoning and Architecture Notes

This document explains why the system was implemented this way and how each design choice maps to the plan.

## 1. Why a Lightweight GraphRAG Instead of Full GraphRAG

The architecture intentionally avoids heavy community summarization and expensive global indexing passes. The target hardware profile is 8GB-16GB RAM, so the system emphasizes:

1. Incremental ingestion
- New data is merged into existing graph nodes and edges.
- No full graph rebuild for each update.

2. Dual-level retrieval
- Low-level retrieval handles factual local context.
- High-level retrieval uses centrality to identify systemic bridge institutions.

3. Bounded inference settings
- Context window capped to 4000 tokens.
- Traversal depth capped by MAX_HOPS.

## 2. Data Model Reasoning

Node choices:
- Institution: the contagion sink/source for risk outcomes
- Company: financial exposure anchors from holdings and filings
- Sector: macro grouping for scenario shocks
- RiskFactor: semantic bridge between filing language and graph reasoning
- TextChunk: auditable evidence unit from 10-K sections

Edge choices:
- INVESTED_IN: direct exposure from 13-F holdings
- VULNERABLE_TO: extracted susceptibility from risk-factor disclosures
- MENTIONS: provenance link from evidence text to risk concept
- CORRELATED_WITH: systemic coupling channel (sector-sector or risk-sector)

Temporal reasoning:
- Relationship properties carry filing_date/as_of fields for temporal interpretation.
- This supports future extension into full temporal graph snapshots.

## 3. Ingestion Pipeline Reasoning

1. 13-F ingestion builds exposure topology
- Institutions connected to companies by investment edges.
- Enables direct and indirect shock propagation pathing.

2. 10-K Item 1A ingestion builds conceptual risk topology
- Risk factor text is chunked with overlap to avoid losing cross-boundary context.
- Risk factors are extracted from each chunk.

3. Hybrid extraction strategy
- First attempt with local LLM for richer concept extraction.
- Fallback to heuristic keyword mapping for deterministic operation when local model is unavailable.

4. Entity resolution strategy
- Deterministic keying by CIK or ticker when available.
- Normalized name fallback for imperfect filings.

## 4. Retrieval and Ranking Reasoning

Low-level retrieval:
- 1-hop graph neighborhood provides precise relationship facts.
- Keyword-matched chunks provide textual evidence for explanations.

High-level retrieval:
- Betweenness centrality identifies bridge institutions likely to amplify systemic shocks.
- Distance from scenario sector gives a closeness proxy for impact speed.
- Combined risk score balances both effects:
  - 65% closeness proxy
  - 35% bridge score

Why this weighting:
- Contagion risk generally increases with shorter propagation paths.
- Bridge role matters but should not dominate immediate exposure effects.

## 5. Security Reasoning

GraphRAG systems can be vulnerable to logical poisoning via malicious edges. To reduce that risk:

1. Allowlist relation types
- Only explicitly approved relations are persisted.

2. Confidence thresholding
- Low-confidence extracted relations are dropped.

3. Source metadata retention
- Each relation stores source_doc and date for traceability.

These are lightweight, practical controls suitable for student-scale deployments.

## 6. Why Local File-Backed Graph and This Stack

Local file-backed graph backend (default):
- Runs fully on constrained machines without Docker or admin rights.
- Persists graph state in a JSON file, so CLI runs remain incremental.
- Keeps the project reproducible for student labs and university PCs.

Optional Memgraph backend:
- Supported for users who later want a dedicated graph database.
- Uses the same application interface through backend abstraction.

Python stack:
- requests + BeautifulSoup for flexible SEC ingestion and filing parsing.
- networkx for mature, auditable centrality algorithms.
- Ollama integration enables local LLM inference under hardware constraints.

## 7. Boundaries and Non-Goals

The following are intentionally outside this implementation scope:

1. Evaluation code integration (excluded per requirement)
2. Full enterprise-grade SEC parsing coverage for all filing edge cases
3. Production hardening features (distributed ingestion, full access control, advanced anomaly detection)

## 8. Further Reading

To deepen understanding, study these areas in order:

1. Graph algorithms for financial contagion
- Betweenness and closeness centrality in directed weighted graphs
- Path constraints and systemic risk propagation

2. Temporal knowledge graphs
- Valid-time and transaction-time edge modeling
- Temporal slicing for before/after event analysis

3. GraphRAG architecture patterns
- Dual-level retrieval versus community summarization
- Trade-offs among retrieval precision, latency, and token efficiency

4. Robust SEC data engineering
- Filing format variation handling
- Entity resolution and canonical graph identity systems

5. Security for graph reasoning systems
- Logical poisoning attack patterns
- Relation validation and anomaly subgraph detection

## 9. Recommended Next Extensions

1. Add temporal edge versioning and expiry policies.
2. Add correlation ingestion from market time-series.
3. Add path attribution scoring (edge confidence-aware shortest paths).
4. Add external evaluation runner (RAGAS) as a separate module.
