"""
Capture service - orchestrates the main capture flow.

Slack message -> AI classification -> Notion filing -> Slack confirmation
"""
import logging
from datetime import datetime

from app.ai.classifier import Classifier
from app.core.models import Destination, InboxLogRecord, InboxLogStatus
from app.messaging.protocol import IncomingMessage, MessagingPlatform, OutgoingMessage
from app.notion.databases import DatabaseService

logger = logging.getLogger(__name__)


def format_confirmation(
    destination: Destination,
    name: str,
    confidence: float,
    url: str,
) -> str:
    """
    Format the Slack confirmation message.

    Args:
        destination: Where the record was filed.
        name: Name of the created record.
        confidence: AI confidence score.
        url: URL to the Notion record.

    Returns:
        Formatted confirmation message.
    """
    dest_display = destination.value.capitalize()

    if destination == Destination.NEEDS_REVIEW:
        return (
            f"I'm not sure how to classify this (confidence: {confidence:.0%})\n\n"
            f"Could you repost with a prefix?\n"
            f"- `person:` ... for people\n"
            f"- `project:` ... for projects\n"
            f"- `idea:` ... for ideas\n"
            f"- `admin:` ... for tasks/errands\n\n"
            f"Or reply `fix: [category]` to classify this one."
        )

    msg = f"Filed as *{dest_display}*\n\n"
    msg += f"*{name}*\n"
    msg += f"Confidence: {confidence:.0%}\n"

    if url:
        msg += f"<{url}|View in Notion>\n"

    msg += "\nReply `fix: [your correction]` if this is wrong.\n"
    msg += "Example: `fix: this should be people, not projects`"

    return msg


class CaptureService:
    """
    Orchestrates the capture flow.

    Handles new messages from any messaging platform, classifies them,
    creates Notion records, and sends confirmations.
    """

    def __init__(
        self,
        classifier: Classifier,
        database: DatabaseService,
        messenger: MessagingPlatform,
    ):
        """
        Initialize capture service.

        Args:
            classifier: AI classifier for message classification.
            database: Database service for Notion operations.
            messenger: Messaging platform for sending replies.
        """
        self.classifier = classifier
        self.database = database
        self.messenger = messenger

    async def handle_capture(self, message: IncomingMessage) -> None:
        """
        Process a new capture from any platform.

        This is the main entry point for new messages. It:
        1. Classifies the message with AI
        2. Creates a record in the appropriate Notion database
        3. Logs the capture to the Inbox Log
        4. Sends a confirmation reply

        Args:
            message: The incoming message to process.
        """
        start_time = datetime.now()
        logger.info(f"Processing capture: {message.text[:50]}...")

        try:
            # 1. Classify the message
            classification = await self.classifier.classify(message.text)

            # 2. Create record in appropriate database
            record = await self.database.create_record(classification)

            # 3. Log to Inbox Log
            log_record = InboxLogRecord(
                original_text=message.text,
                filed_to=classification.destination,
                destination_name=record.name,
                destination_url=record.url,
                confidence=classification.confidence,
                status=(
                    InboxLogStatus.NEEDS_REVIEW
                    if classification.needs_review
                    else InboxLogStatus.FILED
                ),
                created=datetime.now(),
                platform=message.platform,
                platform_ref=message.message_id,
                notion_record_id=record.id,
            )
            await self.database.create_inbox_log(log_record)

            # 4. Send confirmation reply
            confirmation = format_confirmation(
                destination=classification.destination,
                name=record.name,
                confidence=classification.confidence,
                url=record.url,
            )

            await self.messenger.send_message(
                OutgoingMessage(
                    channel_id=message.channel_id,
                    thread_id=message.message_id,
                    text=confirmation,
                )
            )

            elapsed = (datetime.now() - start_time).total_seconds()
            logger.info(
                f"Capture complete: {classification.destination.value} "
                f"'{record.name}' ({elapsed:.2f}s)"
            )

        except Exception as e:
            logger.error(f"Capture failed: {e}", exc_info=True)

            # Send error message
            await self.messenger.send_message(
                OutgoingMessage(
                    channel_id=message.channel_id,
                    thread_id=message.message_id,
                    text=f"Failed to process capture: {e}\n\nPlease try again.",
                )
            )
