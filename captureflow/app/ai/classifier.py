"""
AI-powered message classification.
"""
import json
import logging
import re
from typing import Any

from app.ai.protocol import AIProvider
from app.ai.prompts import (
    CLASSIFICATION_PROMPT,
    CLASSIFICATION_SYSTEM,
    FORCED_CLASSIFICATION_PROMPT,
)
from app.core.models import ClassificationResult, Destination

logger = logging.getLogger(__name__)


def clean_json_response(response: str) -> str:
    """
    Clean AI response to extract valid JSON.

    Handles common issues like markdown code blocks.
    """
    # Remove markdown code blocks
    response = re.sub(r"```json\s*", "", response)
    response = re.sub(r"```\s*", "", response)
    return response.strip()


def parse_destination(value: str) -> Destination:
    """Convert string to Destination enum."""
    value = value.lower().strip()
    try:
        return Destination(value)
    except ValueError:
        logger.warning(f"Unknown destination '{value}', defaulting to needs_review")
        return Destination.NEEDS_REVIEW


class Classifier:
    """
    Classifies captured messages into categories.

    Uses AI to analyze message content and determine the appropriate
    destination database (people, projects, ideas, admin) with
    extracted structured data.
    """

    def __init__(self, ai_provider: AIProvider):
        """
        Initialize classifier.

        Args:
            ai_provider: The AI provider to use for classification.
        """
        self.ai = ai_provider

    async def classify(self, message_text: str) -> ClassificationResult:
        """
        Classify a message and extract structured data.

        Args:
            message_text: The raw message text from the user.

        Returns:
            ClassificationResult with destination, confidence, and data.
        """
        prompt = CLASSIFICATION_PROMPT.format(message_text=message_text)

        try:
            response = await self.ai.complete_json(
                prompt=prompt,
                system=CLASSIFICATION_SYSTEM,
                max_tokens=1024,
            )

            cleaned = clean_json_response(response)
            parsed = json.loads(cleaned)

            destination = parse_destination(parsed.get("destination", "needs_review"))
            confidence = float(parsed.get("confidence", 0.0))
            data = parsed.get("data", {})

            # Force needs_review if confidence is too low
            if confidence < 0.6 and destination != Destination.NEEDS_REVIEW:
                logger.info(
                    f"Low confidence ({confidence}), overriding to needs_review"
                )
                destination = Destination.NEEDS_REVIEW
                data["original_text"] = message_text
                data["reason"] = f"Low confidence: {confidence}"

            result = ClassificationResult(
                destination=destination,
                confidence=confidence,
                data=data,
                raw_response=response,
            )

            logger.info(
                f"Classified as {destination.value} "
                f"(confidence: {confidence:.2f}): {data.get('name', 'unnamed')}"
            )
            return result

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse classification JSON: {e}")
            return ClassificationResult(
                destination=Destination.NEEDS_REVIEW,
                confidence=0.0,
                data={
                    "original_text": message_text,
                    "reason": f"JSON parse error: {e}",
                },
                raw_response=response if "response" in dir() else None,
            )
        except Exception as e:
            logger.error(f"Classification failed: {e}", exc_info=True)
            return ClassificationResult(
                destination=Destination.NEEDS_REVIEW,
                confidence=0.0,
                data={
                    "original_text": message_text,
                    "reason": f"Classification error: {e}",
                },
            )

    async def reclassify(
        self,
        original_text: str,
        forced_destination: Destination,
    ) -> dict[str, Any]:
        """
        Re-classify a message with a forced destination.

        Used for the "fix" command when user corrects a misclassification.

        Args:
            original_text: The original message text.
            forced_destination: The correct destination category.

        Returns:
            Extracted data for the forced destination.
        """
        prompt = FORCED_CLASSIFICATION_PROMPT.format(
            original_text=original_text,
            destination=forced_destination.value,
        )

        try:
            response = await self.ai.complete_json(
                prompt=prompt,
                system="Extract structured data. Return only valid JSON.",
                max_tokens=512,
            )

            cleaned = clean_json_response(response)
            data = json.loads(cleaned)

            logger.info(
                f"Re-classified as {forced_destination.value}: "
                f"{data.get('name', 'unnamed')}"
            )
            return data

        except Exception as e:
            logger.error(f"Re-classification failed: {e}", exc_info=True)
            # Return minimal data on failure
            return {"name": original_text[:100], "notes": original_text}
