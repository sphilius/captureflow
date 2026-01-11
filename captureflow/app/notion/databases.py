"""
Notion database operations for Second Brain.

Provides high-level methods for creating and managing records
in each of the five databases.
"""
import logging
from datetime import datetime
from typing import Any, Optional

from app.core.models import (
    AdminRecord,
    AdminStatus,
    ClassificationResult,
    Destination,
    HowToRecord,
    IdeaRecord,
    InboxLogRecord,
    InboxLogStatus,
    NotionRecord,
    PeopleRecord,
    ProjectRecord,
    ProjectStatus,
)
from app.notion.client import NotionClient

logger = logging.getLogger(__name__)


class DatabaseService:
    """
    High-level database operations for Second Brain.

    Handles creating records in the appropriate database based on
    classification results and managing the inbox log.
    """

    def __init__(self, notion: NotionClient):
        """
        Initialize database service.

        Args:
            notion: Configured Notion client.
        """
        self.notion = notion

    def _get_page_url(self, page: dict) -> str:
        """Extract the URL from a Notion page."""
        return page.get("url", "")

    async def create_record(
        self,
        classification: ClassificationResult,
    ) -> NotionRecord:
        """
        Create a record in the appropriate database.

        Routes to the correct database based on classification destination.

        Args:
            classification: The classification result with destination and data.

        Returns:
            NotionRecord with the created record details.
        """
        destination = classification.destination
        data = classification.data

        if destination == Destination.PEOPLE:
            return await self.create_people_record(
                PeopleRecord(
                    name=data.get("name", "Unnamed"),
                    context=data.get("context"),
                    follow_ups=data.get("follow_ups"),
                    tags=data.get("tags", []),
                    last_touched=datetime.now(),
                )
            )
        elif destination == Destination.PROJECTS:
            status_str = data.get("status", "active")
            try:
                status = ProjectStatus(status_str)
            except ValueError:
                status = ProjectStatus.ACTIVE

            return await self.create_project_record(
                ProjectRecord(
                    name=data.get("name", "Unnamed"),
                    status=status,
                    next_action=data.get("next_action"),
                    notes=data.get("notes"),
                    tags=data.get("tags", []),
                    last_touched=datetime.now(),
                )
            )
        elif destination == Destination.IDEAS:
            return await self.create_idea_record(
                IdeaRecord(
                    name=data.get("name", "Unnamed"),
                    one_liner=data.get("one_liner"),
                    notes=data.get("notes"),
                    tags=data.get("tags", []),
                    last_touched=datetime.now(),
                )
            )
        elif destination == Destination.ADMIN:
            due_date = data.get("due_date")
            if due_date and isinstance(due_date, str):
                try:
                    due_date = datetime.fromisoformat(due_date)
                except ValueError:
                    due_date = None

            return await self.create_admin_record(
                AdminRecord(
                    name=data.get("name", "Unnamed"),
                    due_date=due_date,
                    status=AdminStatus.TODO,
                    notes=data.get("notes"),
                    created=datetime.now(),
                )
            )
        elif destination == Destination.HOWTO:
            return await self.create_howto_record(
                HowToRecord(
                    name=data.get("name", "Unnamed"),
                    steps=data.get("steps"),
                    tags=data.get("tags", []),
                    source=data.get("source"),
                    last_touched=datetime.now(),
                )
            )
        else:
            # needs_review - create minimal log entry
            return NotionRecord(
                id="",
                url="",
                destination=Destination.NEEDS_REVIEW,
                name=data.get("original_text", "Needs Review")[:100],
            )

    async def create_people_record(self, record: PeopleRecord) -> NotionRecord:
        """Create a record in the People database."""
        properties = {
            "Name": self.notion._title_property(record.name),
            "Context": self.notion._rich_text_property(record.context),
            "Follow-ups": self.notion._rich_text_property(record.follow_ups),
            "Last Touched": self.notion._date_property(record.last_touched),
            "Tags": self.notion._multi_select_property(record.tags),
        }

        page = await self.notion.create_page(
            self.notion.databases[Destination.PEOPLE],
            properties,
        )

        logger.info(f"Created People record: {record.name}")
        return NotionRecord(
            id=page["id"],
            url=self._get_page_url(page),
            destination=Destination.PEOPLE,
            name=record.name,
        )

    async def create_project_record(self, record: ProjectRecord) -> NotionRecord:
        """Create a record in the Projects database."""
        properties = {
            "Name": self.notion._title_property(record.name),
            "Status": self.notion._select_property(record.status.value.capitalize()),
            "Next Action": self.notion._rich_text_property(record.next_action),
            "Notes": self.notion._rich_text_property(record.notes),
            "Last Touched": self.notion._date_property(record.last_touched),
            "Tags": self.notion._multi_select_property(record.tags),
        }

        page = await self.notion.create_page(
            self.notion.databases[Destination.PROJECTS],
            properties,
        )

        logger.info(f"Created Projects record: {record.name}")
        return NotionRecord(
            id=page["id"],
            url=self._get_page_url(page),
            destination=Destination.PROJECTS,
            name=record.name,
        )

    async def create_idea_record(self, record: IdeaRecord) -> NotionRecord:
        """Create a record in the Ideas database."""
        properties = {
            "Name": self.notion._title_property(record.name),
            "One-Liner": self.notion._rich_text_property(record.one_liner),
            "Notes": self.notion._rich_text_property(record.notes),
            "Last Touched": self.notion._date_property(record.last_touched),
            "Tags": self.notion._multi_select_property(record.tags),
        }

        page = await self.notion.create_page(
            self.notion.databases[Destination.IDEAS],
            properties,
        )

        logger.info(f"Created Ideas record: {record.name}")
        return NotionRecord(
            id=page["id"],
            url=self._get_page_url(page),
            destination=Destination.IDEAS,
            name=record.name,
        )

    async def create_admin_record(self, record: AdminRecord) -> NotionRecord:
        """Create a record in the Admin database."""
        properties = {
            "Name": self.notion._title_property(record.name),
            "Due Date": self.notion._date_property(record.due_date),
            "Status": self.notion._select_property(record.status.value),
            "Notes": self.notion._rich_text_property(record.notes),
            "Created": self.notion._date_property(record.created),
        }

        page = await self.notion.create_page(
            self.notion.databases[Destination.ADMIN],
            properties,
        )

        logger.info(f"Created Admin record: {record.name}")
        return NotionRecord(
            id=page["id"],
            url=self._get_page_url(page),
            destination=Destination.ADMIN,
            name=record.name,
        )

    async def create_howto_record(self, record: HowToRecord) -> NotionRecord:
        """Create a record in the HowTo database."""
        properties = {
            "Name": self.notion._title_property(record.name),
            "Steps": self.notion._rich_text_property(record.steps),
            "Tags": self.notion._multi_select_property(record.tags),
            "Source": self.notion._rich_text_property(record.source),
            "Last Touched": self.notion._date_property(record.last_touched),
        }

        page = await self.notion.create_page(
            self.notion.databases[Destination.HOWTO],
            properties,
        )

        logger.info(f"Created HowTo record: {record.name}")
        return NotionRecord(
            id=page["id"],
            url=self._get_page_url(page),
            destination=Destination.HOWTO,
            name=record.name,
        )

    async def create_inbox_log(self, record: InboxLogRecord) -> str:
        """
        Create an entry in the Inbox Log.

        Args:
            record: The inbox log record data.

        Returns:
            The created page ID.
        """
        properties = {
            "Original Text": self.notion._title_property(record.original_text),
            "Filed To": self.notion._select_property(record.filed_to.value.capitalize()),
            "Destination Name": self.notion._rich_text_property(record.destination_name),
            "Destination URL": self.notion._url_property(record.destination_url),
            "Confidence": self.notion._number_property(record.confidence),
            "Status": self.notion._select_property(record.status.value),
            "Created": self.notion._date_property(record.created or datetime.now()),
            "Slack Thread TS": self.notion._rich_text_property(record.platform_ref),
            "Notion Record ID": self.notion._rich_text_property(record.notion_record_id),
        }

        page = await self.notion.create_page(
            self.notion.inbox_log_db_id,
            properties,
        )

        logger.info(f"Created Inbox Log entry for: {record.destination_name}")
        return page["id"]

    async def update_inbox_log(
        self,
        page_id: str,
        filed_to: Destination,
        destination_name: str,
        destination_url: str,
        notion_record_id: str,
        status: InboxLogStatus = InboxLogStatus.FIXED,
    ) -> None:
        """
        Update an Inbox Log entry after a fix.

        Args:
            page_id: The inbox log page to update.
            filed_to: The new destination.
            destination_name: The new record name.
            destination_url: URL of the new record.
            notion_record_id: ID of the new record.
            status: New status (typically Fixed).
        """
        properties = {
            "Filed To": self.notion._select_property(filed_to.value.capitalize()),
            "Destination Name": self.notion._rich_text_property(destination_name),
            "Destination URL": self.notion._url_property(destination_url),
            "Notion Record ID": self.notion._rich_text_property(notion_record_id),
            "Status": self.notion._select_property(status.value),
        }

        await self.notion.update_page(page_id, properties)
        logger.info(f"Updated Inbox Log {page_id} to {filed_to.value}")

    async def find_inbox_log_by_thread(self, thread_ts: str) -> Optional[dict]:
        """
        Find an Inbox Log entry by Slack thread timestamp.

        Args:
            thread_ts: The Slack thread timestamp.

        Returns:
            The matching page or None.
        """
        return await self.notion.find_page_by_property(
            self.notion.inbox_log_db_id,
            "Slack Thread TS",
            thread_ts,
        )

    async def get_active_projects(self, limit: int = 20) -> list[dict]:
        """Get active projects for digest."""
        filter_obj = {
            "property": "Status",
            "select": {"equals": "Active"},
        }
        return await self.notion.query_database(
            self.notion.databases[Destination.PROJECTS],
            filter_obj,
            page_size=limit,
        )

    async def get_people_with_followups(self, limit: int = 10) -> list[dict]:
        """Get people with pending follow-ups."""
        filter_obj = {
            "property": "Follow-ups",
            "rich_text": {"is_not_empty": True},
        }
        return await self.notion.query_database(
            self.notion.databases[Destination.PEOPLE],
            filter_obj,
            page_size=limit,
        )

    async def get_pending_admin_tasks(self, limit: int = 10) -> list[dict]:
        """Get pending admin tasks (todo status, due today or overdue)."""
        filter_obj = {
            "property": "Status",
            "select": {"equals": "Todo"},
        }
        return await self.notion.query_database(
            self.notion.databases[Destination.ADMIN],
            filter_obj,
            page_size=limit,
        )

    async def get_recent_inbox_log(self, days: int = 7, limit: int = 50) -> list[dict]:
        """Get recent inbox log entries for weekly review."""
        from datetime import timedelta
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()

        filter_obj = {
            "property": "Created",
            "date": {"on_or_after": cutoff},
        }
        sorts = [{"property": "Created", "direction": "descending"}]

        return await self.notion.query_database(
            self.notion.inbox_log_db_id,
            filter_obj,
            sorts,
            page_size=limit,
        )
