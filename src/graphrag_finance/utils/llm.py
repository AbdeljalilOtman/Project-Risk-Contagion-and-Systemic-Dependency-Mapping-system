from __future__ import annotations

import json
from typing import Any

import requests

from graphrag_finance.config import get_settings


class OllamaClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._resolved_model: str | None = None

    def _resolve_model(self) -> str | None:
        if self._resolved_model:
            return self._resolved_model

        configured = self.settings.ollama_model.strip()
        tags_url = f"{self.settings.ollama_base_url.rstrip('/')}/api/tags"

        try:
            response = requests.get(tags_url, timeout=self.settings.ollama_timeout_seconds)
            response.raise_for_status()
            models = response.json().get("models", [])
            names = [str(row.get("name", "")).strip() for row in models if str(row.get("name", "")).strip()]
            if configured and configured in names:
                self._resolved_model = configured
                return self._resolved_model
            if names:
                self._resolved_model = names[0]
                return self._resolved_model
        except Exception:
            pass

        if configured:
            self._resolved_model = configured
            return self._resolved_model
        return None

    def generate_json(self, prompt: str) -> dict[str, Any] | None:
        model = self._resolve_model()
        if not model:
            return None

        url = f"{self.settings.ollama_base_url.rstrip('/')}/api/generate"
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_ctx": self.settings.max_context_tokens,
            },
        }
        try:
            response = requests.post(
                url,
                json=payload,
                timeout=self.settings.ollama_timeout_seconds,
            )
            response.raise_for_status()
            raw = response.json().get("response", "").strip()
            if not raw:
                return None
            return json.loads(raw)
        except Exception:
            return None

    def generate_text(self, prompt: str) -> str | None:
        model = self._resolve_model()
        if not model:
            return None

        url = f"{self.settings.ollama_base_url.rstrip('/')}/api/generate"
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_ctx": self.settings.max_context_tokens,
            },
        }
        try:
            response = requests.post(
                url,
                json=payload,
                timeout=self.settings.ollama_timeout_seconds,
            )
            response.raise_for_status()
            return response.json().get("response", "").strip() or None
        except Exception:
            return None
