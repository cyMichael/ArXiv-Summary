"""Abstract LLM provider interface. All backends implement this."""

from __future__ import annotations

from abc import ABC, abstractmethod


class LLMError(RuntimeError):
    """Raised when a provider call fails (network, auth, model missing, etc.)."""


class LLMProvider(ABC):
    name: str
    label: str

    @abstractmethod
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
        """Return the model's text completion for a single chat turn."""

    @abstractmethod
    async def list_models(self) -> list[str]:
        """Return the model ids this provider can serve right now."""

    @abstractmethod
    async def available(self) -> bool:
        """Whether the provider is reachable / configured."""
