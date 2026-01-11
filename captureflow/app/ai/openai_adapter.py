"""
OpenAI adapter implementing the AIProvider protocol.
"""
import logging
from typing import Optional

from openai import AsyncOpenAI

from app.ai.protocol import AIProvider

logger = logging.getLogger(__name__)


class OpenAIProvider(AIProvider):
    """
    OpenAI implementation of AIProvider.

    Uses the OpenAI Python SDK for async API calls.
    """

    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        """
        Initialize OpenAI provider.

        Args:
            api_key: OpenAI API key.
            model: Model to use (e.g., gpt-4o-mini, gpt-4o).
        """
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model
        logger.info(f"Initialized OpenAI provider with model: {model}")

    @property
    def provider_name(self) -> str:
        return "openai"

    async def complete(
        self,
        prompt: str,
        system: Optional[str] = None,
        max_tokens: int = 1024,
    ) -> str:
        """Generate a completion using GPT."""
        try:
            logger.debug(f"Calling OpenAI ({self.model}), prompt length: {len(prompt)}")

            messages = []
            if system:
                messages.append({"role": "system", "content": system})
            messages.append({"role": "user", "content": prompt})

            response = await self.client.chat.completions.create(
                model=self.model,
                max_tokens=max_tokens,
                messages=messages,
            )

            result = response.choices[0].message.content
            logger.debug(f"OpenAI response length: {len(result)}")
            return result

        except Exception as e:
            logger.error(f"OpenAI API error: {e}", exc_info=True)
            raise

    async def complete_json(
        self,
        prompt: str,
        system: Optional[str] = None,
        max_tokens: int = 1024,
    ) -> str:
        """Generate a JSON completion using GPT with JSON mode."""
        try:
            logger.debug(f"Calling OpenAI JSON mode ({self.model})")

            messages = []
            if system:
                messages.append({"role": "system", "content": system})
            messages.append({"role": "user", "content": prompt})

            response = await self.client.chat.completions.create(
                model=self.model,
                max_tokens=max_tokens,
                messages=messages,
                response_format={"type": "json_object"},
            )

            result = response.choices[0].message.content
            logger.debug(f"OpenAI JSON response length: {len(result)}")
            return result

        except Exception as e:
            logger.error(f"OpenAI API error: {e}", exc_info=True)
            raise
