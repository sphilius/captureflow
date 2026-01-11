"""
Fix service - handles correction commands.

When a user replies "fix: [correction]" in a thread, this service
re-classifies the original message and updates the records.
"""
import logging
import re
from typing import Optional

from app.ai.classifier import Classifier
from app.core.models import ClassificationResult, Destination, InboxLogStatus
from app.messaging.protocol import IncomingMessage, MessagingPlatform, OutgoingMessage
from app.notion.databases import DatabaseService

logger = logging.getLogger(__name__)


# Mapping of keywords to destinations
DESTINATION_KEYWORDS: dict[Destination, list[str]] = {
    Destination.PEOPLE: ["people", "person"],
    Destination.PROJECTS: ["projects", "project"],
    Destination.IDEAS: ["ideas", "idea"],
    Destination.ADMIN: ["admin", "task", "errand", "todo"],
    Destination.HOWTO: ["howto", "how-to", "how to", "procedure", "instructions"],
}


def parse_fix_command(text: str) -> Optional[Destination]:
    """
    Parse a fix command to extract the target destination.

    Args:
        text: The message text (e.g., "fix: this should be people")

    Returns:
        The target Destination or None if parsing fails.
    """
    # Extract text after "fix:"
    match = re.match(r"fix:\s*(.+)", text, re.IGNORECASE)
    if not match:
        return None

    correction = match.group(1).lower().strip()

    # Find matching destination
    for destination, keywords in DESTINATION_KEYWORDS.items():
        for keyword in keywords:
            if keyword in correction:
                return destination

    return None


def extract_original_text(inbox_log_page: dict) -> Optional[str]:
    """Extract the original text from an inbox log page."""
    try:
        title_prop = inbox_log_page.get("properties", {}).get("Original Text", {})
        title_list = title_prop.get("title", [])
        if title_list:
            return title_list[0].get("text", {}).get("content", "")
    except (KeyError, IndexError, TypeError):
        pass
    return None


class FixService:
    """
    Handles fix commands for correcting misclassifications.

    When a user replies with "fix: [category]", this service:
    1. Finds the original inbox log entry
    2. Re-classifies with the forced category
    3. Creates a new record in the correct database
    4. Updates the inbox log
    5. Sends confirmation
    """

    def __init__(
        self,
        classifier: Classifier,
        database: DatabaseService,
        messenger: MessagingPlatform,
    ):
        """
        Initialize fix service.

        Args:
            classifier: AI classifier for re-classification.
            database: Database service for Notion operations.
            messenger: Messaging platform for sending replies.
        """
        self.classifier = classifier
        self.database = database
        self.messenger = messenger

    async def handle_fix(self, message: IncomingMessage) -> None:
        """
        Process a fix command.

        Args:
            message: The incoming thread reply with fix command.
        """
        logger.info(f"Processing fix command: {message.text}")

        try:
            # 1. Parse the fix command
            new_destination = parse_fix_command(message.text)
            if not new_destination:
                await self._send_help(message)
                return

            # 2. Find the original inbox log entry by thread
            thread_ts = message.thread_id
            if not thread_ts:
                await self._send_error(message, "Could not find original message.")
                return

            inbox_log = await self.database.find_inbox_log_by_thread(thread_ts)
            if not inbox_log:
                await self._send_error(
                    message,
                    "Could not find the original capture in the inbox log.",
                )
                return

            # 3. Get the original text
            original_text = extract_original_text(inbox_log)
            if not original_text:
                await self._send_error(message, "Could not retrieve original text.")
                return

            # 4. Re-classify with forced destination
            data = await self.classifier.reclassify(original_text, new_destination)

            # 5. Create new record in correct database
            classification = ClassificationResult(
                destination=new_destination,
                confidence=1.0,  # User-confirmed
                data=data,
            )
            record = await self.database.create_record(classification)

            # 6. Update inbox log
            await self.database.update_inbox_log(
                page_id=inbox_log["id"],
                filed_to=new_destination,
                destination_name=record.name,
                destination_url=record.url,
                notion_record_id=record.id,
                status=InboxLogStatus.FIXED,
            )

            # 7. Send confirmation
            await self.messenger.send_message(
                OutgoingMessage(
                    channel_id=message.channel_id,
                    thread_id=message.thread_id,
                    text=(
                        f"Fixed! Re-filed as *{new_destination.value.capitalize()}*\n\n"
                        f"*{record.name}*\n"
                        f"<{record.url}|View in Notion>"
                    ),
                )
            )

            logger.info(f"Fix complete: {new_destination.value} '{record.name}'")

        except Exception as e:
            logger.error(f"Fix failed: {e}", exc_info=True)
            await self._send_error(message, str(e))

    async def _send_help(self, message: IncomingMessage) -> None:
        """Send help message for invalid fix commands."""
        await self.messenger.send_message(
            OutgoingMessage(
                channel_id=message.channel_id,
                thread_id=message.thread_id,
                text=(
                    "I couldn't understand that fix command.\n\n"
                    "Try: `fix: this should be people` or `fix: move to projects`\n\n"
                    "Valid categories: *people*, *projects*, *ideas*, *admin*, *howto*"
                ),
            )
        )

    async def _send_error(self, message: IncomingMessage, error: str) -> None:
        """Send error message."""
        await self.messenger.send_message(
            OutgoingMessage(
                channel_id=message.channel_id,
                thread_id=message.thread_id,
                text=f"Fix failed: {error}",
            )
        )

    def is_fix_command(self, text: str) -> bool:
        """Check if message is a fix command."""
        return text.lower().strip().startswith("fix:")
