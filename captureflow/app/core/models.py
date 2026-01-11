"""
Domain models shared across the application.
"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class Destination(str, Enum):
    """Classification destinations for captured thoughts."""
    PEOPLE = "people"
    PROJECTS = "projects"
    IDEAS = "ideas"
    ADMIN = "admin"
    HOWTO = "howto"
    NEEDS_REVIEW = "needs_review"


class ProjectStatus(str, Enum):
    """Status options for projects."""
    ACTIVE = "active"
    WAITING = "waiting"
    BLOCKED = "blocked"
    SOMEDAY = "someday"
    DONE = "done"


class AdminStatus(str, Enum):
    """Status options for admin tasks."""
    TODO = "Todo"
    DONE = "Done"


class InboxLogStatus(str, Enum):
    """Status options for inbox log entries."""
    FILED = "Filed"
    NEEDS_REVIEW = "Needs Review"
    FIXED = "Fixed"


@dataclass
class ClassificationResult:
    """Result from AI classification."""
    destination: Destination
    confidence: float
    data: dict[str, Any]
    raw_response: Optional[str] = None

    @property
    def needs_review(self) -> bool:
        """Check if confidence is too low for automatic filing."""
        return self.confidence < 0.6 or self.destination == Destination.NEEDS_REVIEW


@dataclass
class PeopleRecord:
    """Data for a People database record."""
    name: str
    context: Optional[str] = None
    follow_ups: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    last_touched: Optional[datetime] = None


@dataclass
class ProjectRecord:
    """Data for a Projects database record."""
    name: str
    status: ProjectStatus = ProjectStatus.ACTIVE
    next_action: Optional[str] = None
    notes: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    last_touched: Optional[datetime] = None


@dataclass
class IdeaRecord:
    """Data for an Ideas database record."""
    name: str
    one_liner: Optional[str] = None
    notes: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    last_touched: Optional[datetime] = None


@dataclass
class AdminRecord:
    """Data for an Admin database record."""
    name: str
    due_date: Optional[datetime] = None
    status: AdminStatus = AdminStatus.TODO
    notes: Optional[str] = None
    created: Optional[datetime] = None


@dataclass
class HowToRecord:
    """Data for a HowTo database record."""
    name: str
    steps: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    source: Optional[str] = None
    last_touched: Optional[datetime] = None


@dataclass
class InboxLogRecord:
    """Data for an Inbox Log database record."""
    original_text: str
    filed_to: Destination
    destination_name: Optional[str] = None
    destination_url: Optional[str] = None
    confidence: float = 0.0
    status: InboxLogStatus = InboxLogStatus.FILED
    created: Optional[datetime] = None
    platform: str = "slack"
    platform_ref: Optional[str] = None  # Message ID for threading
    notion_record_id: Optional[str] = None  # For updates via fix command


@dataclass
class NotionRecord:
    """Result from creating a Notion record."""
    id: str
    url: str
    destination: Destination
    name: str
