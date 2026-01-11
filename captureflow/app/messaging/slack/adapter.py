"""
Slack adapter implementing the MessagingPlatform protocol.

Uses Slack Bolt SDK with Socket Mode for secure, firewall-friendly connections.
"""
import logging
from typing import Optional

from slack_bolt.async_app import AsyncApp
from slack_bolt.adapter.socket_mode.async_handler import AsyncSocketModeHandler

from app.messaging.protocol import (
    IncomingMessage,
    MessageHandler,
    MessagingPlatform,
    OutgoingMessage,
)

logger = logging.getLogger(__name__)


class SlackAdapter(MessagingPlatform):
    """
    Slack implementation of MessagingPlatform.

    Uses Socket Mode for connection, which doesn't require a public URL.
    """

    def __init__(
        self,
        bot_token: str,
        app_token: str,
        channel_id: str,
    ):
        """
        Initialize Slack adapter.

        Args:
            bot_token: Slack bot token (xoxb-...)
            app_token: Slack app-level token (xapp-...)
            channel_id: Channel ID to monitor for captures
        """
        self.bot_token = bot_token
        self.app_token = app_token
        self.channel_id = channel_id

        # Initialize Slack Bolt app
        self.app = AsyncApp(token=bot_token)

        # Handler storage
        self._message_handler: Optional[MessageHandler] = None
        self._thread_reply_handler: Optional[MessageHandler] = None

        # Socket mode handler
        self._socket_handler: Optional[AsyncSocketModeHandler] = None

        # Set up event listeners
        self._setup_listeners()

    @property
    def platform_name(self) -> str:
        return "slack"

    def _setup_listeners(self) -> None:
        """Configure Slack event listeners."""

        @self.app.event("message")
        async def handle_message_event(event: dict, say) -> None:
            """Handle all message events and route appropriately."""
            try:
                # Filter: only monitor configured channel
                if event.get("channel") != self.channel_id:
                    return

                # Filter: ignore bot messages
                if event.get("bot_id"):
                    logger.debug("Ignoring bot message")
                    return

                # Filter: ignore message subtypes (edits, deletes, etc.)
                subtype = event.get("subtype")
                if subtype and subtype != "thread_broadcast":
                    logger.debug(f"Ignoring message subtype: {subtype}")
                    return

                # Convert to platform-agnostic message
                msg = IncomingMessage(
                    platform="slack",
                    channel_id=event["channel"],
                    message_id=event["ts"],
                    thread_id=event.get("thread_ts"),
                    user_id=event.get("user", "unknown"),
                    text=event.get("text", ""),
                    timestamp=event["ts"],
                    raw=event,
                )

                # Route to appropriate handler
                if msg.is_thread_reply:
                    if self._thread_reply_handler:
                        logger.debug(f"Routing thread reply: {msg.text[:50]}...")
                        await self._thread_reply_handler(msg)
                    else:
                        logger.debug("No thread reply handler registered")
                else:
                    if self._message_handler:
                        logger.info(f"Processing new message: {msg.text[:50]}...")
                        await self._message_handler(msg)
                    else:
                        logger.debug("No message handler registered")

            except Exception as e:
                logger.error(f"Error handling Slack message: {e}", exc_info=True)

    async def start(self) -> None:
        """Start the Socket Mode connection."""
        logger.info(f"Starting Slack adapter (channel: {self.channel_id})")
        self._socket_handler = AsyncSocketModeHandler(self.app, self.app_token)
        await self._socket_handler.start_async()

    async def stop(self) -> None:
        """Stop the Socket Mode connection."""
        logger.info("Stopping Slack adapter")
        if self._socket_handler:
            await self._socket_handler.close_async()

    async def send_message(self, message: OutgoingMessage) -> None:
        """Send a message to a channel or thread."""
        try:
            await self.app.client.chat_postMessage(
                channel=message.channel_id,
                text=message.text,
                thread_ts=message.thread_id,
            )
            logger.debug(f"Sent message to {message.channel_id}")
        except Exception as e:
            logger.error(f"Failed to send message: {e}", exc_info=True)
            raise

    async def send_dm(self, user_id: str, text: str) -> None:
        """Send a direct message to a user."""
        try:
            # Open DM channel with user
            response = await self.app.client.conversations_open(users=[user_id])
            dm_channel = response["channel"]["id"]

            # Send message
            await self.app.client.chat_postMessage(
                channel=dm_channel,
                text=text,
            )
            logger.debug(f"Sent DM to user {user_id}")
        except Exception as e:
            logger.error(f"Failed to send DM: {e}", exc_info=True)
            raise

    def on_message(self, handler: MessageHandler) -> None:
        """Register handler for new channel messages."""
        self._message_handler = handler
        logger.debug("Registered message handler")

    def on_thread_reply(self, handler: MessageHandler) -> None:
        """Register handler for thread replies."""
        self._thread_reply_handler = handler
        logger.debug("Registered thread reply handler")
