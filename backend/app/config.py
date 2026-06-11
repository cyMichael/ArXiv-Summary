"""Application settings, loaded from environment / .env file."""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ directory (parent of app/)
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUTS_DIR = DATA_DIR / "outputs"
TEMPLATES_DIR = BASE_DIR / "templates"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Ollama (default local backend)
    ollama_host: str = "http://localhost:11434"

    # Optional free / free-tier cloud backends. Empty => listed but disabled.
    hf_token: str = ""
    openrouter_api_key: str = ""
    groq_api_key: str = ""
    cerebras_api_key: str = ""
    together_api_key: str = ""

    # Tectonic binary used to compile .tex -> .pdf
    tectonic_bin: str = "tectonic"

    # SQLite database path
    db_path: Path = DATA_DIR / "arxiv.db"

    # When set, FastAPI serves the built frontend (single-service / hosted mode).
    # Empty during local dev, where the Vite dev server serves the UI on :5173.
    static_dir: str = ""

    def api_key_for(self, env_var: str) -> str:
        """Look up a provider's API key by its declared env-var name."""
        return str(getattr(self, env_var.lower(), "") or "")


settings = Settings()

# Ensure runtime directories exist.
DATA_DIR.mkdir(parents=True, exist_ok=True)
OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
