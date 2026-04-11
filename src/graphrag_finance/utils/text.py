from __future__ import annotations

import re


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def normalize_key(text: str) -> str:
    lowered = text.lower().strip()
    lowered = re.sub(r"[^a-z0-9]+", "_", lowered)
    return lowered.strip("_")


def to_float(value: str | None, default: float = 0.0) -> float:
    if not value:
        return default
    try:
        return float(str(value).replace(",", ""))
    except ValueError:
        return default
