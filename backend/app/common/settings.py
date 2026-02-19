from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings


def _load_env() -> None:
    """Load .env file from the backend root directory."""
    env_path = Path(__file__).resolve().parent.parent.parent / ".env"
    load_dotenv(env_path)


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # App
    app_name: str = "Web Editor Backend"
    debug: bool = False

    # LM Studio
    lm_studio_base_url: str = "http://localhost:1234/v1"
    lm_studio_vision_model: str = "local-model"
    lm_studio_text_base_url: str = "http://localhost:1234/v1"
    lm_studio_text_model: str = "local-model"

    # A2A agents service
    agents_service_url: str = "http://localhost:9000"

    # Storage
    upload_dir: str = "uploads"
    max_upload_size_mb: int = 50

    # CORS
    cors_origins: list[str] = ["http://localhost:5173"]

    model_config = {
        "env_prefix": "",
        "case_sensitive": False,
    }


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance. Loads .env on first call."""
    _load_env()
    return Settings()
