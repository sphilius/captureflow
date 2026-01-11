"""
Factory for creating messaging platform instances.
"""
import logging
from app.config import Settings
from app.messaging.protocol import MessagingPlatform

logger = logging.getLogger(__name__)


def get_messaging_platform(settings: Settings) -> MessagingPlatform:
    """
    Create the configured messaging platform adapter.

    Args:
        settings: Application settings containing platform configuration.

    Returns:
        Configured MessagingPlatform instance.

    Raises:
        NotImplementedError: If the configured platform is not yet implemented.
        ValueError: If the platform is unknown.
    """
    platform = settings.messaging_platform

    if platform == "slack":
        from app.messaging.slack.adapter import SlackAdapter

        logger.info("Creating Slack adapter")
        return SlackAdapter(
            bot_token=settings.slack_bot_token,
            app_token=settings.slack_app_token,
            channel_id=settings.slack_channel_id,
        )

    elif platform == "discord":
        raise NotImplementedError(
            "Discord adapter not yet implemented. "
            "Contributions welcome! Implement MessagingPlatform protocol."
        )

    elif platform == "telegram":
        raise NotImplementedError(
            "Telegram adapter not yet implemented. "
            "Contributions welcome! Implement MessagingPlatform protocol."
        )

    else:
        raise ValueError(f"Unknown messaging platform: {platform}")
