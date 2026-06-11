"""Provider registry — resolves a backend by name and describes availability.

Ollama is the local default. Every other backend is an OpenAI-compatible cloud
provider that becomes available once its API key is set in backend/.env.
"""

from __future__ import annotations

from ..config import settings
from ..schemas import ProviderInfo
from .base import LLMProvider
from .cloud import CLOUD_PROVIDER_CLASSES
from .ollama import OllamaProvider
from .openai_compat import OpenAICompatProvider

DEFAULT_PROVIDER = "ollama"


def _build_registry() -> dict[str, LLMProvider]:
    providers: dict[str, LLMProvider] = {"ollama": OllamaProvider()}
    for cls in CLOUD_PROVIDER_CLASSES:
        providers[cls.name] = cls(settings.api_key_for(cls.api_key_env))
    return providers


_PROVIDERS = _build_registry()


def get_provider(name: str) -> LLMProvider:
    try:
        return _PROVIDERS[name]
    except KeyError:
        raise ValueError(f"Unknown provider '{name}'. Known: {list(_PROVIDERS)}")


async def _note_for(name: str, provider: LLMProvider, available: bool, models: list[str]) -> str | None:
    if name == "ollama":
        if not available:
            return "Ollama not reachable. Run `ollama serve`, then `ollama pull qwen2.5`."
        if not models:
            return "No local models found. Pull one, e.g. `ollama pull qwen2.5`."
        return None
    if isinstance(provider, OpenAICompatProvider) and not available:
        return provider.setup_hint()
    return None


async def describe_providers() -> list[ProviderInfo]:
    """List providers with live availability + model lists for the UI dropdown."""
    infos: list[ProviderInfo] = []
    for name, provider in _PROVIDERS.items():
        available = await provider.available()
        models = await provider.list_models() if available else []
        infos.append(
            ProviderInfo(
                name=name,
                label=provider.label,
                available=available,
                default=(name == DEFAULT_PROVIDER),
                models=models,
                note=await _note_for(name, provider, available, models),
            )
        )
    return infos
