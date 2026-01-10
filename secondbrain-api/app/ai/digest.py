"""
Digest generation using AI.

Generates daily and weekly digests from Notion data.
"""
import logging
from datetime import datetime
from typing import Any

from app.ai.protocol import AIProvider
from app.ai.prompts import (
    DAILY_DIGEST_PROMPT,
    DAILY_DIGEST_SYSTEM,
    WEEKLY_REVIEW_PROMPT,
    WEEKLY_REVIEW_SYSTEM,
)

logger = logging.getLogger(__name__)


def format_daily_context(
    projects: list[dict],
    people: list[dict],
    admin: list[dict],
) -> str:
    """
    Format Notion data for daily digest prompt.

    Args:
        projects: Active projects from Notion.
        people: People with follow-ups.
        admin: Pending admin tasks.

    Returns:
        Formatted context string for the AI prompt.
    """
    context = "ACTIVE PROJECTS:\n"
    for i, p in enumerate(projects, 1):
        props = p.get("properties", {})
        name = _extract_title(props.get("Name", {}))
        status = _extract_select(props.get("Status", {}))
        next_action = _extract_rich_text(props.get("Next Action", {}))

        context += f"{i}. {name}\n"
        context += f"   Status: {status}\n"
        context += f"   Next Action: {next_action or 'None specified'}\n\n"

    context += "\nPEOPLE TO FOLLOW UP WITH:\n"
    for i, p in enumerate(people, 1):
        props = p.get("properties", {})
        name = _extract_title(props.get("Name", {}))
        follow_ups = _extract_rich_text(props.get("Follow-ups", {}))

        context += f"{i}. {name}\n"
        context += f"   Follow-up: {follow_ups or 'None'}\n\n"

    context += "\nTASKS DUE:\n"
    for i, a in enumerate(admin, 1):
        props = a.get("properties", {})
        name = _extract_title(props.get("Name", {}))
        due_date = _extract_date(props.get("Due Date", {}))

        context += f"{i}. {name}\n"
        context += f"   Due: {due_date or 'No date'}\n\n"

    return context


def format_weekly_context(
    inbox_log: list[dict],
    projects: list[dict],
) -> tuple[str, int]:
    """
    Format Notion data for weekly review prompt.

    Args:
        inbox_log: Recent inbox log entries.
        projects: Active projects.

    Returns:
        Tuple of (formatted context string, total captures count).
    """
    context = "=== ITEMS CAPTURED THIS WEEK ===\n\n"

    category_counts: dict[str, int] = {}

    for i, item in enumerate(inbox_log, 1):
        props = item.get("properties", {})
        original_text = _extract_title(props.get("Original Text", {}))
        filed_to = _extract_select(props.get("Filed To", {}))
        dest_name = _extract_rich_text(props.get("Destination Name", {}))
        status = _extract_select(props.get("Status", {}))

        # Count by category
        category_counts[filed_to] = category_counts.get(filed_to, 0) + 1

        context += f"{i}. [{filed_to}] {dest_name or original_text[:50]}\n"
        if status == "Needs Review":
            context += "   * NEEDS REVIEW\n"
        context += "\n"

    context += "\n=== ACTIVE PROJECTS STATUS ===\n\n"
    for i, p in enumerate(projects, 1):
        props = p.get("properties", {})
        name = _extract_title(props.get("Name", {}))
        status = _extract_select(props.get("Status", {}))
        next_action = _extract_rich_text(props.get("Next Action", {}))

        context += f"{i}. {name}\n"
        context += f"   Status: {status}\n"
        context += f"   Next: {next_action or 'None specified'}\n\n"

    context += "\n=== CAPTURE SUMMARY ===\n"
    for cat, count in category_counts.items():
        context += f"{cat}: {count}\n"

    return context, len(inbox_log)


def _extract_title(prop: dict) -> str:
    """Extract text from a title property."""
    try:
        title_list = prop.get("title", [])
        if title_list:
            return title_list[0].get("text", {}).get("content", "Untitled")
    except (IndexError, KeyError, TypeError):
        pass
    return "Untitled"


def _extract_rich_text(prop: dict) -> str:
    """Extract text from a rich text property."""
    try:
        text_list = prop.get("rich_text", [])
        if text_list:
            return text_list[0].get("text", {}).get("content", "")
    except (IndexError, KeyError, TypeError):
        pass
    return ""


def _extract_select(prop: dict) -> str:
    """Extract value from a select property."""
    try:
        select = prop.get("select")
        if select:
            return select.get("name", "Unknown")
    except (KeyError, TypeError):
        pass
    return "Unknown"


def _extract_date(prop: dict) -> str:
    """Extract date from a date property."""
    try:
        date = prop.get("date")
        if date:
            return date.get("start", "")
    except (KeyError, TypeError):
        pass
    return ""


class DigestGenerator:
    """
    Generates daily and weekly digests using AI.
    """

    def __init__(self, ai_provider: AIProvider):
        """
        Initialize digest generator.

        Args:
            ai_provider: The AI provider for generating summaries.
        """
        self.ai = ai_provider

    async def generate_daily_digest(
        self,
        projects: list[dict],
        people: list[dict],
        admin: list[dict],
    ) -> str:
        """
        Generate a daily digest.

        Args:
            projects: Active projects from Notion.
            people: People with follow-ups.
            admin: Pending admin tasks.

        Returns:
            The formatted daily digest text.
        """
        logger.info("Generating daily digest")

        context = format_daily_context(projects, people, admin)
        current_date = datetime.now().strftime("%Y-%m-%d")

        prompt = DAILY_DIGEST_PROMPT.format(
            context=context,
            current_date=current_date,
        )

        try:
            digest = await self.ai.complete(
                prompt=prompt,
                system=DAILY_DIGEST_SYSTEM,
                max_tokens=1024,
            )
            logger.info("Daily digest generated successfully")
            return digest
        except Exception as e:
            logger.error(f"Failed to generate daily digest: {e}", exc_info=True)
            raise

    async def generate_weekly_review(
        self,
        inbox_log: list[dict],
        projects: list[dict],
    ) -> str:
        """
        Generate a weekly review.

        Args:
            inbox_log: Recent inbox log entries (last 7 days).
            projects: Active projects.

        Returns:
            The formatted weekly review text.
        """
        logger.info("Generating weekly review")

        context, total_captures = format_weekly_context(inbox_log, projects)

        prompt = WEEKLY_REVIEW_PROMPT.format(
            context=context,
            total_captures=total_captures,
        )

        try:
            review = await self.ai.complete(
                prompt=prompt,
                system=WEEKLY_REVIEW_SYSTEM,
                max_tokens=1500,
            )
            logger.info("Weekly review generated successfully")
            return review
        except Exception as e:
            logger.error(f"Failed to generate weekly review: {e}", exc_info=True)
            raise
