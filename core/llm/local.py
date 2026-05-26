from __future__ import annotations

import json
import os
import urllib.request


class LocalLLM:
    """Small adapter for local LLM runtimes. Falls back cleanly when none exists."""

    def __init__(self, model: str | None = None, base_url: str | None = None) -> None:
        self.model = model or os.environ.get("ALPHAFORGE_LLM_MODEL", "llama3.1")
        self.base_url = (base_url or os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434")).rstrip("/")

    def generate(self, prompt: str, timeout: int = 8) -> str | None:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.2},
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/api/generate",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
            return body.get("response")
        except Exception:
            return None

    def status(self, timeout: int = 1) -> dict[str, object]:
        req = urllib.request.Request(
            f"{self.base_url}/api/tags",
            headers={"Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
            models = [item.get("name") for item in payload.get("models", []) if item.get("name")]
            return {
                "provider": "ollama",
                "enabled": os.environ.get("ALPHAFORGE_ENABLE_LLM", "0") == "1",
                "reachable": True,
                "base_url": self.base_url,
                "model": self.model,
                "available_models": models[:8],
            }
        except Exception as exc:
            return {
                "provider": "ollama",
                "enabled": os.environ.get("ALPHAFORGE_ENABLE_LLM", "0") == "1",
                "reachable": False,
                "base_url": self.base_url,
                "model": self.model,
                "available_models": [],
                "error": str(exc),
            }
