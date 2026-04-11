from __future__ import annotations

import csv
from pathlib import Path

from graphrag_finance.graph.store_protocol import GraphStoreProtocol
from graphrag_finance.utils.text import normalize_key


def load_sector_correlations_csv(store: GraphStoreProtocol, csv_path: str) -> int:
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Correlation file not found: {csv_path}")

    count = 0
    with path.open("r", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            source = (row.get("source_sector") or "").strip()
            target = (row.get("target_sector") or "").strip()
            coefficient = float(row.get("coefficient") or 0.0)
            as_of = (row.get("as_of") or "").strip() or "unknown"
            if not source or not target:
                continue

            source_key = normalize_key(source)
            target_key = normalize_key(target)

            store.upsert_sector(source_key, source)
            store.upsert_sector(target_key, target)
            store.add_correlation(source_key, target_key, coefficient, as_of)
            count += 1

    return count
