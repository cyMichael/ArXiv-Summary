"""Ollama provider — local, default backend. Talks to the Ollama HTTP API."""

from __future__ import annotations

import httpx

from ..config import settings
from .base import LLMError, LLMProvider


class OllamaProvider(LLMProvider):
    name = "ollama"
    label = "Ollama (local)"

    def __init__(self, host: str | None = None) -> None:
        self.host = (host or settings.ollama_host).rstrip("/")

    async def generate(
        self,
        *,
        system: str,
        prompt: str,
        model: str,
        temperature: float = 0.3,
        max_tokens: int = 2048,
        json_mode: bool = False,
    ) -> str:
        payload: dict = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        if json_mode:
            payload["format"] = "json"

        try:
            async with httpx.AsyncClient(timeout=600.0) as client:
                resp = await client.post(f"{self.host}/api/chat", json=payload)
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPStatusError as exc:
            raise LLMError(
                f"Ollama returned {exc.response.status_code}. "
                f"Is the model '{model}' pulled? Try `ollama pull {model}`."
            ) from exc
        except httpx.RequestError as exc:
            raise LLMError(
                f"Could not reach Ollama at {self.host}. Is `ollama serve` running? ({exc})"
            ) from exc

        return (data.get("message") or {}).get("content", "")

    async def list_models(self) -> list[str]:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(f"{self.host}/api/tags")
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError:
            return []
        return sorted(m["name"] for m in data.get("models", []))

    async def available(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.host}/api/tags")
                return resp.status_code == 200
        except httpx.HTTPError:
            return False
