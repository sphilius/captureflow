"""
Anthropic (Claude) adapter implementing the AIProvider protocol.
"""
import logging
from typing import Optional

from anthropic import AsyncAnthropic

from app.ai.protocol import AIProvider

logger = logging.getLogger(__name__)


class AnthropicProvider(AIProvider):
    """
    Anthropic implementation of AIProvider.

    Uses the Anthropic Python SDK for async API calls.
    """

    def __init__(self, api_key: str, model: str = "claude-3-5-haiku-20241022"):
        """
        Initialize Anthropic provider.

        Args:
            api_key: Anthropic API key.
            model: Model to use (e.g., claude-3-5-haiku-20241022, claude-3-5-sonnet-20241022).
        """
        self.client = AsyncAnthropic(api_key=api_key)
        self.model = model
        logger.info(f"Initialized Anthropic provider with model: {model}")

    @property
    def provider_name(self) -> str:
        return "anthropic"

    async def complete(
        self,
        prompt: str,
        system: Optional[str] = None,
        max_tokens: int = 1024,
    ) -> str:
        """Generate a completion using Claude."""
        try:
            logger.debug(f"Calling Claude ({self.model}), prompt length: {len(prompt)}")

            response = await self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system or "",
                messages=[{"role": "user", "content": prompt}],
            )

            result = response.content[0].text
            logger.debug(f"Claude response length: {len(result)}")
            return result

        except Exception as e:
            logger.error(f"Anthropic API error: {e}", exc_info=True)
            raise
