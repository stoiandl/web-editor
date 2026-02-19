"""Factory functions for creating pydantic-ai model instances pointing at LM Studio."""

from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from app.common.settings import get_settings


def get_vision_model() -> OpenAIChatModel:
    """Return an OpenAIChatModel configured for the LM Studio vision model."""
    settings = get_settings()
    return OpenAIChatModel(
        settings.lm_studio_vision_model,
        provider=OpenAIProvider(
            base_url=settings.lm_studio_base_url,
            api_key="lm-studio",
        ),
    )


def get_text_model() -> OpenAIChatModel:
    """Return an OpenAIChatModel configured for the LM Studio text model."""
    settings = get_settings()
    return OpenAIChatModel(
        settings.lm_studio_text_model,
        provider=OpenAIProvider(
            base_url=settings.lm_studio_text_base_url,
            api_key="lm-studio",
        ),
    )
