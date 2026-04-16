"""
RAGAS evaluation for the GraphRAG Financial Risk Contagion system.

Calls the local FastAPI backend for each question in tests/eval/testset.jsonl,
extracts the answer + retrieved context, then runs RAGAS metrics with a local
Ollama judge model. Outputs CSV + markdown summary in data/eval/.

Prerequisites:
    1. Backend running:  python start_api.py
    2. Ollama running:   ollama serve
    3. Judge model:      ollama pull llama3.2:3b
    4. Embeddings:       ollama pull nomic-embed-text
"""

import json
import time
from pathlib import Path
from typing import List, Dict, Any

import requests
import pandas as pd
from datasets import Dataset

from langchain_ollama import ChatOllama, OllamaEmbeddings
from ragas import evaluate
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.metrics import (
    faithfulness,
    answer_relevancy,
    context_precision,
    context_recall,
)
from ragas.run_config import RunConfig

# ---------------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------------
API_BASE = "http://127.0.0.1:8000"
TESTSET_PATH = Path("tests/eval/testset.jsonl")
OUTPUT_DIR = Path("data/eval")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

JUDGE_MODEL = "llama3.2:3b"          # small, fast judge
EMBED_MODEL = "nomic-embed-text"     # for context_precision / context_recall
OLLAMA_URL = "http://localhost:11434"

# Generous timeouts because Ollama on a laptop is slow
RUN_CONFIG = RunConfig(
    timeout=240,        # per LLM call
    max_retries=3,
    max_wait=60,
    max_workers=1,      # serial: 1 Ollama instance can't handle parallelism
)


# ---------------------------------------------------------------------------
# STEP 1 — Load the test set
# ---------------------------------------------------------------------------
def load_testset(path: Path) -> List[Dict[str, str]]:
    print(f"[1/5] Loading test set from {path}")
    samples = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                samples.append(json.loads(line))
    print(f"      Loaded {len(samples)} questions")
    return samples


# ---------------------------------------------------------------------------
# STEP 2 — Run the GraphRAG system on each question
# ---------------------------------------------------------------------------
def query_graphrag(question: str) -> Dict[str, Any]:
    """Hit the FastAPI /api/query endpoint and return its JSON response."""
    response = requests.post(
        f"{API_BASE}/api/query",
        json={"question": question},
        timeout=120,
    )
    response.raise_for_status()
    return response.json()


def extract_contexts(api_response: Dict[str, Any]) -> List[str]:
    """
    Flatten everything that was 'retrieved' for the LLM into a list of strings.
    RAGAS treats each string as one piece of retrieved context.

    The /api/query response includes:
      - contagion_paths: list of path objects (each is a chain of nodes)
      - institutions:    ranked list of exposed institutions
      - evidence:        text chunks from filings (if present)
    """
    contexts = []

    # Contagion paths -> stringified chains
    for path in api_response.get("contagion_paths", []) or []:
        if isinstance(path, dict):
            nodes = path.get("nodes") or path.get("path") or []
            if nodes:
                chain = " -> ".join(str(n) for n in nodes)
                contexts.append(f"Contagion path: {chain}")
        elif isinstance(path, list):
            contexts.append("Contagion path: " + " -> ".join(str(n) for n in path))

    # Institutions -> one line each
    for inst in api_response.get("institutions", []) or []:
        if isinstance(inst, dict):
            name = inst.get("name", "Unknown")
            score = inst.get("risk_score") or inst.get("score") or "N/A"
            contexts.append(f"Exposed institution: {name} (risk score {score})")

    # Evidence chunks (raw text from filings)
    for ev in api_response.get("evidence", []) or []:
        if isinstance(ev, dict):
            text = ev.get("text") or ev.get("content")
            if text:
                contexts.append(text[:500])  # cap chunk length
        elif isinstance(ev, str):
            contexts.append(ev[:500])

    # Fallback: never return an empty context list (RAGAS errors on empty lists)
    if not contexts:
        contexts = ["No retrieved context returned by the system for this query."]

    return contexts


def collect_responses(samples: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    print(f"[2/5] Querying GraphRAG backend at {API_BASE}")
    enriched = []
    for i, sample in enumerate(samples, start=1):
        q = sample["question"]
        print(f"      [{i}/{len(samples)}] {q[:70]}...")
        t0 = time.time()
        try:
            api_resp = query_graphrag(q)
            answer = api_resp.get("answer", "").strip()
            contexts = extract_contexts(api_resp)
            elapsed = time.time() - t0
            print(f"         OK in {elapsed:.1f}s — answer: {len(answer)} chars, "
                  f"contexts: {len(contexts)}")
            enriched.append({
                "question": q,
                "answer": answer,
                "contexts": contexts,
                "ground_truth": sample.get("ground_truth", ""),
                "latency_sec": round(elapsed, 2),
            })
        except Exception as e:
            print(f"         FAILED: {e}")
            enriched.append({
                "question": q,
                "answer": f"[ERROR] {e}",
                "contexts": ["error"],
                "ground_truth": sample.get("ground_truth", ""),
                "latency_sec": -1,
            })
    return enriched


# ---------------------------------------------------------------------------
# STEP 3 — Build a Hugging Face Dataset for RAGAS
# ---------------------------------------------------------------------------
def build_dataset(enriched: List[Dict[str, Any]]) -> Dataset:
    print(f"[3/5] Building RAGAS dataset")
    return Dataset.from_list([
        {
            "question":     row["question"],
            "answer":       row["answer"],
            "contexts":     row["contexts"],
            "ground_truth": row["ground_truth"],
        }
        for row in enriched
    ])


# ---------------------------------------------------------------------------
# STEP 4 — Set up the local judge LLM and run RAGAS
# ---------------------------------------------------------------------------
def run_ragas(dataset: Dataset):
    print(f"[4/5] Running RAGAS with judge={JUDGE_MODEL}, embeddings={EMBED_MODEL}")
    print(f"      This will take a while — ~10 minutes for 10 questions")

    judge_llm = ChatOllama(
        model=JUDGE_MODEL,
        base_url=OLLAMA_URL,
        temperature=0.0,
        num_ctx=4096,
    )
    judge_embeddings = OllamaEmbeddings(
        model=EMBED_MODEL,
        base_url=OLLAMA_URL,
    )

    wrapped_llm = LangchainLLMWrapper(judge_llm)
    wrapped_embeddings = LangchainEmbeddingsWrapper(judge_embeddings)

    metrics = [
        faithfulness,        # Does the answer stay grounded in the contexts?
        answer_relevancy,    # Does the answer address the question?
        context_precision,   # Are the retrieved contexts actually relevant?
        context_recall,      # Did retrieval find everything in ground truth?
    ]

    result = evaluate(
        dataset=dataset,
        metrics=metrics,
        llm=wrapped_llm,
        embeddings=wrapped_embeddings,
        run_config=RUN_CONFIG,
        raise_exceptions=False,   # don't crash on a single bad sample
    )
    return result


# ---------------------------------------------------------------------------
# STEP 5 — Save results
# ---------------------------------------------------------------------------
def save_results(result, enriched: List[Dict[str, Any]]):
    print(f"[5/5] Saving results to {OUTPUT_DIR}")

    df = result.to_pandas()
    df["latency_sec"] = [row["latency_sec"] for row in enriched]

    csv_path = OUTPUT_DIR / "ragas_results.csv"
    df.to_csv(csv_path, index=False)
    print(f"      Wrote per-question CSV: {csv_path}")

    # Aggregate scores
    metric_cols = ["faithfulness", "answer_relevancy",
                   "context_precision", "context_recall"]
    summary = {}
    for col in metric_cols:
        if col in df.columns:
            summary[col] = float(df[col].dropna().mean())

    summary["mean_latency_sec"] = float(
        df.loc[df["latency_sec"] > 0, "latency_sec"].mean()
    )
    summary["p95_latency_sec"] = float(
        df.loc[df["latency_sec"] > 0, "latency_sec"].quantile(0.95)
    )
    summary["n_questions"] = len(df)

    json_path = OUTPUT_DIR / "ragas_summary.json"
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"      Wrote summary JSON:  {json_path}")

    md_path = OUTPUT_DIR / "ragas_summary.md"
    with md_path.open("w", encoding="utf-8") as f:
        f.write("# RAGAS Evaluation Results\n\n")
        f.write(f"**Test set size:** {summary['n_questions']} questions  \n")
        f.write(f"**Judge model:** `{JUDGE_MODEL}`  \n")
        f.write(f"**Generator model:** `gemma4` (your system default)\n\n")
        f.write("## Metric scores (0–1 scale, higher is better)\n\n")
        f.write("| Metric | Score | Target | Pass |\n")
        f.write("|--------|-------|--------|------|\n")
        targets = {
            "faithfulness":      0.85,
            "answer_relevancy":  0.85,
            "context_precision": 0.80,
            "context_recall":    0.75,
        }
        for col in metric_cols:
            if col in summary:
                score = summary[col]
                tgt = targets[col]
                ok = "✓" if score >= tgt else "✗"
                f.write(f"| {col} | **{score:.3f}** | ≥ {tgt:.2f} | {ok} |\n")
        f.write("\n## Performance\n\n")
        f.write(f"- **Mean latency:** {summary['mean_latency_sec']:.1f} s\n")
        f.write(f"- **95th percentile latency:** {summary['p95_latency_sec']:.1f} s\n")
    print(f"      Wrote markdown summary: {md_path}")

    print("\n=== SUMMARY ===")
    for k, v in summary.items():
        if isinstance(v, float):
            print(f"  {k:25s}: {v:.3f}")
        else:
            print(f"  {k:25s}: {v}")


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
def main():
    samples = load_testset(TESTSET_PATH)
    enriched = collect_responses(samples)
    dataset = build_dataset(enriched)
    result = run_ragas(dataset)
    save_results(result, enriched)
    print("\nDone.")


if __name__ == "__main__":
    main()