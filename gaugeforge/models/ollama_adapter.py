# REUSE-CHECKED: openai|adapter|httpx -> openai_adapter.py needs the optional openai package and a key; this talks to Ollama's native API with the core httpx dependency.
"""Key-free adapter for open vision models served locally by Ollama."""
import os
from base64 import b64encode
from pathlib import Path

import httpx

from .base import Response

DEFAULT_HOST = "http://localhost:11434"


class OllamaAdapter:
    """Sends only the PNG and question to /api/chat with greedy decoding and thinking disabled."""

    def __init__(self, name: str, host: str | None = None, timeout: float = 600):
        self.name = name
        self.base_url = (host or os.getenv("OLLAMA_HOST") or DEFAULT_HOST).rstrip("/")
        if "://" not in self.base_url:
            self.base_url = "http://" + self.base_url
        self.model_id = f"ollama:{name}"
        self.client = httpx.AsyncClient(base_url=self.base_url, timeout=timeout)

    async def answer(self, image_path: Path, question: str) -> Response:
        image = b64encode(image_path.read_bytes()).decode()
        result = await self.client.post("/api/chat", json={
            "model": self.name, "stream": False, "think": False, "keep_alive": "30m",
            "options": {"temperature": 0, "seed": 0, "num_predict": 4096},
            "messages": [{"role": "user", "content": question, "images": [image]}],
        })
        result.raise_for_status()
        body = result.json()
        return Response(body.get("message", {}).get("content") or "", body.get("prompt_eval_count"),
                        body.get("eval_count"))

    async def close(self) -> None:
        await self.client.aclose()
