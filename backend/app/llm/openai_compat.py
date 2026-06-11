"""Generic OpenAI-compatible chat-completions provider.

Most hosted open-source LLM gateways — Hugging Face, OpenRouter, Groq, Cerebras,
Together, and others — expose an OpenAI-style ``POST {base_url}/chat/completions``
endpoint authenticated with a bearer token. This base class implements that
contract once; a concrete backend only declares its base URL, the environment
variable that holds its API key, and a curated list of open-source models.
"""

from __future__ import annotations

import httpx

from .base import LLMError, LLMProvider


class OpenAICompatProvider(LLMProvider):
    """Base for any backend speaking the OpenAI chat-completions protocol."""

    #: short machine name, e.g. "openrouter"
    name: str = ""
    #: human-facing label, e.g. "OpenRouter (cloud)"
    label: str = ""
    #: API root, without the trailing /chat/completions
    base_url: str = ""
    #: name of the env var holding the API key (shown in setup hints)
    api_key_env: str = ""
    #: where to obtain a (free) key, shown in the UI hint
    signup_url: str = ""
    #: curated open-source instruct models offered in the dropdown
    catalog: list[str] = []

    def __init__(self, api_key: str | None) -> None:
        self.api_key = (api_key or "").strip()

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
        if not self.api_key:
            raise LLMError(
                f"{self.label} is not configured. Set {self.api_key_env} in backend/.env."
            )

        def build_payload(with_json: bool) -> dict:
            payload: dict = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": False,
            }
            if with_json:
                payload["response_format"] = {"type": "json_object"}
            return payload

        headers = {"Authorization": f"Bearer {self.api_key}"}
        url = f"{self.base_url}/chat/completions"

        async with httpx.AsyncClient(timeout=600.0) as client:
            try:
                resp = await client.post(url, json=build_payload(json_mode), headers=headers)
                # Some models reject response_format; retry once without it.
                if json_mode and resp.status_code == 400:
                    resp = await client.post(url, json=build_payload(False), headers=headers)
                resp.raise_for_status()
                data = resp.json()
            except httpx.HTTPStatusError as exc:
                raise LLMError(
                    f"{self.label} returned {exc.response.status_code}: "
                    f"{exc.response.text[:300]}"
                ) from exc
            except httpx.RequestError as exc:
                raise LLMError(f"Could not reach {self.label} ({exc}).") from exc

        choices = data.get("choices") or []
        if not choices:
            raise LLMError(f"{self.label} returned no choices: {str(data)[:300]}")
        return choices[0]["message"]["content"]

    async def list_models(self) -> list[str]:
        return list(self.catalog) if self.api_key else []

    async def available(self) -> bool:
        return bool(self.api_key)

    def setup_hint(self) -> str:
        hint = f"Set {self.api_key_env} in backend/.env to enable."
        if self.signup_url:
            hint += f" Get a free key at {self.signup_url}"
        return hint
