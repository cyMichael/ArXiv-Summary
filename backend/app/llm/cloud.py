"""Concrete free / free-tier cloud backends, all OpenAI-compatible.

Each serves open-source models and offers a free key. They appear in the UI as
soon as their API key is present in ``backend/.env``; until then they are listed
but disabled with a setup hint. Model catalogs are curated and editable — add or
remove entries here as providers change their free offerings.
"""

from __future__ import annotations

from .openai_compat import OpenAICompatProvider


class HuggingFaceProvider(OpenAICompatProvider):
    name = "huggingface"
    label = "Hugging Face (cloud)"
    base_url = "https://router.huggingface.co/v1"
    api_key_env = "HF_TOKEN"
    signup_url = "https://huggingface.co/settings/tokens"
    catalog = [
        "meta-llama/Llama-3.3-70B-Instruct",
        "meta-llama/Llama-3.1-8B-Instruct",
        "Qwen/Qwen2.5-72B-Instruct",
        "Qwen/Qwen2.5-7B-Instruct",
        "mistralai/Mistral-7B-Instruct-v0.3",
    ]


class OpenRouterProvider(OpenAICompatProvider):
    name = "openrouter"
    label = "OpenRouter (cloud)"
    base_url = "https://openrouter.ai/api/v1"
    api_key_env = "OPENROUTER_API_KEY"
    signup_url = "https://openrouter.ai/keys"
    # OpenRouter exposes free open-source variants via the ":free" suffix.
    catalog = [
        "meta-llama/llama-3.3-70b-instruct:free",
        "qwen/qwen-2.5-72b-instruct:free",
        "google/gemma-2-9b-it:free",
        "mistralai/mistral-7b-instruct:free",
        "deepseek/deepseek-r1:free",
    ]


class GroqProvider(OpenAICompatProvider):
    name = "groq"
    label = "Groq (cloud)"
    base_url = "https://api.groq.com/openai/v1"
    api_key_env = "GROQ_API_KEY"
    signup_url = "https://console.groq.com/keys"
    catalog = [
        "llama-3.3-70b-versatile",
        "llama-3.1-8b-instant",
        "qwen-2.5-32b",
        "gemma2-9b-it",
        "deepseek-r1-distill-llama-70b",
    ]


class CerebrasProvider(OpenAICompatProvider):
    name = "cerebras"
    label = "Cerebras (cloud)"
    base_url = "https://api.cerebras.ai/v1"
    api_key_env = "CEREBRAS_API_KEY"
    signup_url = "https://cloud.cerebras.ai"
    catalog = [
        "llama-3.3-70b",
        "llama3.1-8b",
        "qwen-3-32b",
    ]


class TogetherProvider(OpenAICompatProvider):
    name = "together"
    label = "Together AI (cloud)"
    base_url = "https://api.together.xyz/v1"
    api_key_env = "TOGETHER_API_KEY"
    signup_url = "https://api.together.xyz/settings/api-keys"
    catalog = [
        "meta-llama/Llama-3.3-70B-Instruct-Turbo-Free",
        "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",
        "Qwen/Qwen2.5-7B-Instruct-Turbo",
    ]


#: Order in which cloud backends appear after Ollama in the UI.
CLOUD_PROVIDER_CLASSES = [
    HuggingFaceProvider,
    OpenRouterProvider,
    GroqProvider,
    CerebrasProvider,
    TogetherProvider,
]
