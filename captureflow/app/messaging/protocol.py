"""
Abstract messaging platform protocol.

This module defines the interface that all messaging platforms must implement,
enabling platform-agnostic capture and notification logic.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Optional


@dataclass
class IncomingMessage:
    """Platform-agnostic incoming message."""

    platform: str  # "slack", "discord", "telegram"
    channel_id: str  # Platform-specific channel identifier
    message_id: str  # Unique message ID (for threading)
    thread_id: Optional[str]  # Parent message ID if this is a reply
    user_id: str  # Who sent it
    text: str  # Message content
    timestamp: str  # Platform timestamp (for replies)
    raw: dict[str, Any]  # Original platform payload (escape hatch)

    @property
    def is_thread_reply(self) -> bool:
        """Check if this message is a reply in a thread."""
        return self.thread_id is not None and self.thread_id != self.message_id


@dataclass
class OutgoingMessage:
    """Platform-agnostic outgoing message."""

    channel_id: str
    text: str
    thread_id: Optional[str] = None  # Reply to specific message


# Type alias for message handlers
MessageHandler = Callable[[IncomingMessage], Awaitable[None]]


class MessagingPlatform(ABC):
    """
    Abstract base for all messaging platforms.

    Implementations must handle:
    - Connection lifecycle (start/stop)
    - Message sending (channel, thread, DM)
    - Event registration (new messages, thread replies)
    """

    @property
    @abstractmethod
    def platform_name(self) -> str:
        """Return platform identifier (e.g., 'slack', 'discord')."""
        pass

    @abstractmethod
    async def start(self) -> None:
        """
        Start listening for messages.

        This should establish connection to the platform and begin
        receiving events. For Socket Mode platforms, this opens the
        WebSocket connection.
        """
        pass

    @abstractmethod
    async def stop(self) -> None:
        """
        Graceful shutdown.

        Close connections and clean up resources.
        """
        pass

    @abstractmethod
    async def send_message(self, message: OutgoingMessage) -> None:
        """
        Send a message to a channel or thread.

        Args:
            message: The message to send, including channel and optional thread.
        """
        pass

    @abstractmethod
    async def send_dm(self, user_id: str, text: str) -> None:
        """
        Send a direct message to a user.

        Used for digests and personal notifications.

        Args:
            user_id: Platform-specific user identifier.
            text: Message content.
        """
        pass

    @abstractmethod
    def on_message(self, handler: MessageHandler) -> None:
        """
        Register handler for new channel messages (not thread replies).

        Args:
            handler: Async function to call when a new message arrives.
        """
        pass

    @abstractmethod
    def on_thread_reply(self, handler: MessageHandler) -> None:
        """
        Register handler for thread replies.

        Used for fix commands and other conversational interactions.

        Args:
            handler: Async function to call when a thread reply arrives.
        """
        pass
