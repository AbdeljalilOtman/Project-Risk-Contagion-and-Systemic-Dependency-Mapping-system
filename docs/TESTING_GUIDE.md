# Testing Guide: Lightweight GraphRAG Financial Contagion System

This guide explains how to test the implementation from unit tests to end-to-end contagion analysis.

## 1. Testing Scope

The implementation is tested at four levels:

1. Unit tests
- Text chunking overlap and boundary behavior
- Entity resolution (deterministic keying and concept normalization)
- Relation filtering (security guardrails)
- Query planning (sector/percentage extraction)
- Graph ranking logic (centrality and distance-based scoring)

2. Integration tests
- Graph schema initialization in the active backend
- Demo ingestion pipeline
- Retrieval + reasoning flow for contagion questions

3. Data quality checks
- Presence of required node labels and edge types
- Temporal attributes on inserted relations
- Basic cardinality sanity checks

4. Performance sanity checks
- Query returns within acceptable latency for demo graph
- Max hop constraints respected
- Context stays bounded under configured token limits

## 2. Prerequisites

1. Python 3.11+
2. Optional: running Ollama model (for richer text synthesis)

Install dependencies:

```bash
pip install -r requirements.txt
```

## 3. Environment Setup

Create .env file:

```bash
copy .env.example .env
```

Set at least:
- SEC_USER_AGENT
- GRAPH_BACKEND=local
- LOCAL_GRAPH_PATH=data/local_graph_store.json
- OLLAMA_BASE_URL and OLLAMA_MODEL (optional but recommended)

## 4. Unit Tests

Run all unit tests:

```bash
pytest -q
```

Expected result:
- All tests in tests/ pass.

If a test fails, debug in this order:
1. Deterministic logic (chunking/entity keys)
2. Security threshold configuration in .env
3. Graph projection assumptions in ranking tests

## 5. Integration Test: Demo Dataset

Step 1. Initialize graph schema:

```bash
python -m graphrag_finance.main init-schema
```

Step 1.1 (optional). Reset the local graph file:

```bash
python -m graphrag_finance.main reset-store
```

Step 2. Ingest demo data:

```bash
python -m graphrag_finance.main ingest-demo --file data/demo_dataset.json
```

Expected JSON keys in output:
- institutions
- companies
- holdings
- chunks
- relationships
- correlations

Step 3. List sectors:

```bash
python -m graphrag_finance.main list-sectors
```

Expected to include sectors like Automotive and Regional Insurance.

Step 4. Run contagion query:

```bash
python -m graphrag_finance.main ask --question "If the automotive sector experiences a 20% downturn, which regional banks are most at risk?"
```

Expected output characteristics:
- Non-empty answer text
- top_institutions list sorted by risk_score
- bridge_institutions list with betweenness values
- paths list showing multi-hop chains
- supporting_chunks list with filing evidence snippets

## 6. Integration Test: SEC Ingestion

Example ingestion command:

```bash
python -m graphrag_finance.main ingest-sec --company-ciks 0000320193 0000789019 --manager-ciks 0001067983 --limit10k 1 --limit13f 1
```

Validation checklist:
1. Holdings count is non-zero when 13F info tables are parseable.
2. Chunk count is non-zero for successfully extracted 10-K Item 1A sections.
3. Relationship count is non-zero if extraction found supported risk factors.
4. Ask-query command returns interpretable paths.

## 6.1 Local Actual-Data End-to-End Test

This test runs end-to-end using real SEC data and the local file-backed graph backend.

Step 1. Ensure local backend is active in `.env`:
- GRAPH_BACKEND=local
- LOCAL_GRAPH_PATH=data/local_graph_store.json

Step 2. Clear previous local graph state:

```bash
python -m graphrag_finance.main reset-store
```

Step 3. Initialize schema:

```bash
python -m graphrag_finance.main init-schema
```

Step 4. Ingest actual SEC filings:

```bash
python -m graphrag_finance.main ingest-sec --company-ciks 0000320193 0000789019 --manager-ciks 0001067983 --limit10k 1 --limit13f 1
```

Step 5. Run a real-data contagion query:

```bash
python -m graphrag_finance.main ask --question "If commercial real estate weakens, which institutions are at risk through secondary dependencies?"
```

Pass criteria:
1. `ingest-sec` returns non-zero chunks.
2. `ask` returns JSON with `answer`, `top_institutions`, and `paths` keys.
3. At least one supporting chunk is present when matching text exists.

## 7. Security Testing (Logical Poisoning Defense)

Goal: verify relation filtering rejects unsafe edges.

Procedure:
1. Lower confidence edges below MIN_RELATION_CONFIDENCE.
2. Attempt to ingest synthetic relation with disallowed type (for example OWNS_SECRETLY).
3. Ensure relation is rejected by filter logic and not persisted.

What to verify:
- Only allowed edge types remain in graph.
- Low-confidence extracted edges do not appear in path outputs.

## 8. Hardware-Constrained Testing (8GB Profile)

Use these checks:
1. Set MAX_CONTEXT_TOKENS=4000.
2. Keep MAX_HOPS at 2 or 3.
3. Use a small Ollama model (for example phi3:mini).
4. Run 10 repeated ask queries and monitor response stability.

Pass criteria:
- No out-of-memory failures.
- Stable response latency for the demo graph.
- No severe degradation in answer quality.

## 9. Negative Tests

Run queries with unknown sectors:

```bash
python -m graphrag_finance.main ask --question "If lunar mining crashes, which banks fail first?"
```

Expected behavior:
- Graceful response indicating sector could not be mapped.
- Suggestions of known sectors from graph.

## 10. Regression Test Routine

After each change:
1. pytest -q
2. init-schema
3. ingest-demo
4. ask with 3 fixed benchmark questions

Track the following in a changelog:
- Top-3 institutions per benchmark question
- Number of returned paths
- Presence of at least one supporting chunk

## 11. Evaluation Note

Evaluation framework code is intentionally excluded from this implementation per requirement.
Use this project as the runtime substrate, then add external evaluation scripts later (for example RAGAS) without changing ingestion/retrieval core logic.

## 12. Live SEC Dataset Tests (Actual Data)

These tests query real SEC EDGAR data and verify ingestion primitives against actual filings.

Test file:
- tests/integration/test_sec_live.py

What it covers:
1. Real 10-K listing lookup for Apple (CIK 0000320193)
2. Real Item 1A extraction from a current Apple 10-K
3. Real 13F-HR listing lookup for manager CIK 0001067983

Run on Windows PowerShell:

```powershell
$env:RUN_LIVE_SEC_TESTS="1"
pytest -q tests/integration/test_sec_live.py
```

Run local end-to-end actual-data test:

```powershell
$env:RUN_LIVE_SEC_E2E="1"
pytest -q tests/integration/test_local_actual_e2e.py
```

Why opt-in:
- Live SEC tests depend on network availability and SEC endpoint uptime.
- Keeping these tests off by default prevents false failures in offline or CI-limited environments.

Troubleshooting:
1. If tests fail with HTTP 403, check SEC_USER_AGENT in .env.
2. If tests fail intermittently, rerun once because EDGAR throttling may apply.
3. If zero filings are returned, verify SEC API response shape has not changed.
4. If holdings are zero for one manager CIK, try another filing period or manager CIK.
