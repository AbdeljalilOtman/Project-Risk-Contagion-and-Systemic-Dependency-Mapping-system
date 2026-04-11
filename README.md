# Lightweight GraphRAG for Financial Risk Contagion

This project implements a lightweight GraphRAG pipeline for identifying hidden systemic risk contagion in financial networks, with a design suitable for 8GB-16GB RAM systems.

## What is implemented

- SEC EDGAR ingestion for:
  - 13-F holdings (structured)
  - 10-K Item 1A risk factors (unstructured)
- Temporal Knowledge Graph construction in a local file-backed graph store (default)
- Graph schema with nodes and relations:
  - Nodes: Institution, Company, Sector, RiskFactor, TextChunk
  - Edges: INVESTED_IN, VULNERABLE_TO, MENTIONS, CORRELATED_WITH
- Lightweight dual-level retrieval:
  - Low-level: local 1-hop graph context + supporting chunks
  - High-level: bridge detection with betweenness centrality
- Risk contagion analysis for multi-hop dependency questions
- Relation filtering guardrails for logical poisoning defense
- Unit tests for key components

## What is intentionally excluded

- Evaluation pipeline code (RAGAS and judge model integration) is intentionally not included, per project requirement.

## Quick start

1. Install Python 3.11+.
2. Start Ollama (optional but recommended).
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Install the package in editable mode:

```bash
pip install -e .
```

5. Copy environment file and edit values:

```bash
copy .env.example .env
```

Important defaults in `.env`:
- `GRAPH_BACKEND=local`
- `LOCAL_GRAPH_PATH=data/local_graph_store.json`

6. Initialize graph schema:

```bash
python -m graphrag_finance.main init-schema
```

7. (Optional) reset local graph state before new runs:

```bash
python -m graphrag_finance.main reset-store
```

8. Load demo data:

```bash
python -m graphrag_finance.main ingest-demo
```

9. Run a contagion query:

```bash
python -m graphrag_finance.main ask --question "If the automotive sector experiences a 20% downturn, which regional banks are most at risk?"
```

## SEC data ingestion (real filings)

Use known CIKs for companies and/or institutions:

```bash
python -m graphrag_finance.main ingest-sec --company-ciks 0000320193 0000789019 --manager-ciks 0001067983
```

Run an actual-data local query after ingestion:

```bash
python -m graphrag_finance.main ask --question "If the commercial real estate sector weakens, which institutions are most exposed through multi-hop dependencies?"
```

Notes:
- SEC requests require a valid user agent configured in `.env`.
- Parsing quality depends on filing format variations.
- No Docker is required for the default local backend.

## Live SEC dataset testing

The project includes opt-in tests that hit real SEC EDGAR endpoints.

PowerShell:

```powershell
$env:RUN_LIVE_SEC_TESTS="1"
pytest -q tests/integration/test_sec_live.py
```

Local end-to-end actual-data test (SEC + local graph backend):

```powershell
$env:RUN_LIVE_SEC_E2E="1"
pytest -q tests/integration/test_local_actual_e2e.py
```

These tests validate:
- Listing recent 10-K filings for Apple (CIK `0000320193`)
- Extracting Item 1A risk-factor text from a real 10-K
- Listing recent 13F-HR filings for Berkshire manager CIK `0001067983`

For local end-to-end actual-data validation, follow `docs/TESTING_GUIDE.md` section "Local Actual-Data End-to-End Test".

The tests are skipped by default unless `RUN_LIVE_SEC_TESTS=1` is set.

## Project structure

- `src/graphrag_finance/` core implementation
- `tests/` unit tests
- `docs/TESTING_GUIDE.md` detailed testing process
- `docs/IMPLEMENTATION_REASONING.md` architecture and design rationale
- `docs/EXAMPLE_TESTING_GUIDES.md` scenario-based testing guides

## Hardware-aware defaults

- Context capped to 4000 tokens
- Multi-hop traversal capped to 3 hops
- Lightweight extraction fallback if local LLM is unavailable

## Disclaimer

This is a research and educational prototype, not financial advice.
