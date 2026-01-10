"""
Factory for creating AI provider instances.
"""
import logging
from app.config import Settings
from app.ai.protocol import AIProvider

logger = logging.getLogger(__name__)


def get_ai_provider(settings: Settings) -> AIProvider:
    """
    Create the configured AI provider adapter.

    Args:
        settings: Application settings containing AI configuration.

    Returns:
        Configured AIProvider instance.

    Raises:
        ValueError: If the provider is unknown or misconfigured.
    """
    provider = settings.ai_provider

    if provider == "anthropic":
        from app.ai.anthropic_adapter import AnthropicProvider

        if not settings.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is required for Anthropic provider")

        logger.info(f"Creating Anthropic provider with model: {settings.ai_model}")
        return AnthropicProvider(
            api_key=settings.anthropic_api_key,
            model=settings.ai_model,
        )

    elif provider == "openai":
        from app.ai.openai_adapter import OpenAIProvider

        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required for OpenAI provider")

        logger.info(f"Creating OpenAI provider with model: {settings.ai_model}")
        return OpenAIProvider(
            api_key=settings.openai_api_key,
            model=settings.ai_model,
        )

    else:
        raise ValueError(f"Unknown AI provider: {provider}")
