# Example Testing Guides

This file provides practical scenario-based testing guides you can run repeatedly.

## Guide A: Baseline End-to-End Smoke Test

Goal: verify the full system runs from ingestion to answer generation.

Steps:
1. Ensure `.env` has GRAPH_BACKEND=local
2. python -m graphrag_finance.main reset-store
3. python -m graphrag_finance.main init-schema
4. python -m graphrag_finance.main ingest-demo
5. python -m graphrag_finance.main ask --question "If the automotive sector experiences a 20% downturn, which regional banks are most at risk?"

Expected:
- At least one regional bank in top_institutions.
- At least one path in paths.
- At least one filing snippet in supporting_chunks.

## Guide B: Multi-Hop Sensitivity Test

Goal: confirm MAX_HOPS affects discovered contagion paths.

Steps:
1. Set MAX_HOPS=2 in .env, run ask query, record number of paths.
2. Set MAX_HOPS=3 in .env, run same query, compare.

Expected:
- MAX_HOPS=3 should return equal or more paths.
- Top-1 institution may change if newly reachable bridge paths are discovered.

## Guide C: Security Guardrail Test

Goal: verify low-confidence and unknown relations are blocked.

Steps:
1. Temporarily set MIN_RELATION_CONFIDENCE=0.9.
2. Re-run demo ingestion.
3. Run query and observe reduced path diversity.

Expected:
- Fewer extracted VULNERABLE_TO and MENTIONS edges.
- Contagion explanation becomes more conservative.

## Guide D: Unknown Sector Robustness Test

Goal: confirm graceful handling of out-of-graph questions.

Steps:
1. Ask: "If lunar mining collapses, which institutions are at risk?"

Expected:
- System returns a helpful message with known sectors.
- No crash and no stack trace.

## Guide E: SEC Ingestion Reliability Test

Goal: validate real filing ingestion quality.

Steps:
1. Ensure `.env` has GRAPH_BACKEND=local
2. Use one known manager CIK and one company CIK.
3. Run ingest-sec with limits set to 1.
4. Ask query related to extracted sectors.

Expected:
- holdings > 0 if 13F parse succeeds.
- chunks > 0 if Item 1A is extracted.
- relationships > 0 for successful extraction.

Fast validation command:

```powershell
$env:RUN_LIVE_SEC_E2E="1"
pytest -q tests/integration/test_local_actual_e2e.py
```

## Guide F: Latency Budget Test (Low-End Hardware)

Goal: ensure acceptable interactive performance.

Steps:
1. Use phi3:mini in Ollama.
2. Run the same ask query 10 times.
3. Track average response time externally.

Expected:
- Stable response times for demo graph.
- No memory crashes.

## Guide G: Determinism Test (No LLM Mode)

Goal: validate heuristic fallback behavior.

Steps:
1. Stop Ollama service.
2. Re-run ingest-demo and ask query.

Expected:
- System still produces non-empty answers.
- Output relies on heuristic-extracted risk factors.
