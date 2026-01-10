"""
Abstract AI provider protocol.

This module defines the interface that all AI providers must implement,
enabling provider-agnostic classification and digest generation.
"""
from abc import ABC, abstractmethod
from typing import Optional


class AIProvider(ABC):
    """
    Abstract base for AI providers.

    Implementations must handle API communication with their respective
    AI service (Anthropic, OpenAI, etc.).
    """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return provider identifier (e.g., 'anthropic', 'openai')."""
        pass

    @abstractmethod
    async def complete(
        self,
        prompt: str,
        system: Optional[str] = None,
        max_tokens: int = 1024,
    ) -> str:
        """
        Generate a completion from the AI model.

        Args:
            prompt: The user message/prompt.
            system: Optional system message for context.
            max_tokens: Maximum tokens in response.

        Returns:
            The model's response text.

        Raises:
            Exception: If the API call fails.
        """
        pass

    async def complete_json(
        self,
        prompt: str,
        system: Optional[str] = None,
        max_tokens: int = 1024,
    ) -> str:
        """
        Generate a JSON completion from the AI model.

        Default implementation calls complete(). Providers can override
        to use JSON-specific features (e.g., OpenAI's response_format).

        Args:
            prompt: The user message/prompt.
            system: Optional system message for context.
            max_tokens: Maximum tokens in response.

        Returns:
            The model's JSON response text.
        """
        return await self.complete(prompt, system, max_tokens)
