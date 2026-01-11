"""
Notion API client wrapper.
"""
import logging
from datetime import datetime
from typing import Any, Optional

import httpx
from notion_client import AsyncClient

from app.core.models import Destination

# Notion API version for direct HTTP calls
NOTION_VERSION = "2022-06-28"

logger = logging.getLogger(__name__)


class NotionClient:
    """
    Wrapper around the Notion API client.

    Provides simplified methods for common operations on Second Brain databases.
    """

    def __init__(
        self,
        api_key: str,
        people_db_id: str,
        projects_db_id: str,
        ideas_db_id: str,
        admin_db_id: str,
        howto_db_id: str,
        inbox_log_db_id: str,
    ):
        """
        Initialize Notion client.

        Args:
            api_key: Notion integration API key.
            people_db_id: Database ID for People.
            projects_db_id: Database ID for Projects.
            ideas_db_id: Database ID for Ideas.
            admin_db_id: Database ID for Admin.
            howto_db_id: Database ID for HowTo.
            inbox_log_db_id: Database ID for Inbox Log.
        """
        self.client = AsyncClient(auth=api_key)
        self.api_key = api_key  # Store for direct HTTP calls
        self.databases = {
            Destination.PEOPLE: people_db_id,
            Destination.PROJECTS: projects_db_id,
            Destination.IDEAS: ideas_db_id,
            Destination.ADMIN: admin_db_id,
            Destination.HOWTO: howto_db_id,
            Destination.NEEDS_REVIEW: inbox_log_db_id,  # Goes to inbox log
        }
        self.inbox_log_db_id = inbox_log_db_id
        logger.info("Initialized Notion client")

    def get_database_id(self, destination: Destination) -> str:
        """Get the database ID for a destination."""
        return self.databases.get(destination, self.inbox_log_db_id)

    @staticmethod
    def _title_property(text: str) -> dict:
        """Create a title property value."""
        return {"title": [{"text": {"content": text[:2000]}}]}

    @staticmethod
    def _rich_text_property(text: Optional[str]) -> dict:
        """Create a rich text property value."""
        if not text:
            return {"rich_text": []}
        return {"rich_text": [{"text": {"content": text[:2000]}}]}

    @staticmethod
    def _select_property(value: Optional[str]) -> dict:
        """Create a select property value."""
        if not value:
            return {"select": None}
        return {"select": {"name": value}}

    @staticmethod
    def _multi_select_property(values: list[str]) -> dict:
        """Create a multi-select property value."""
        if not values:
            return {"multi_select": []}
        return {"multi_select": [{"name": v} for v in values[:10]]}

    @staticmethod
    def _date_property(dt: Optional[datetime | str]) -> dict:
        """Create a date property value."""
        if not dt:
            return {"date": None}
        if isinstance(dt, str):
            return {"date": {"start": dt}}
        return {"date": {"start": dt.isoformat()}}

    @staticmethod
    def _number_property(value: float) -> dict:
        """Create a number property value."""
        return {"number": value}

    @staticmethod
    def _url_property(url: Optional[str]) -> dict:
        """Create a URL property value."""
        if not url:
            return {"url": None}
        return {"url": url}

    async def create_page(
        self,
        database_id: str,
        properties: dict[str, Any],
    ) -> dict:
        """
        Create a new page in a Notion database.

        Args:
            database_id: The database to create the page in.
            properties: Property values for the new page.

        Returns:
            The created page object.
        """
        try:
            page = await self.client.pages.create(
                parent={"database_id": database_id},
                properties=properties,
            )
            logger.debug(f"Created page {page['id']} in database {database_id}")
            return page
        except Exception as e:
            logger.error(f"Failed to create Notion page: {e}", exc_info=True)
            raise

    async def update_page(
        self,
        page_id: str,
        properties: dict[str, Any],
    ) -> dict:
        """
        Update an existing Notion page.

        Args:
            page_id: The page to update.
            properties: Property values to update.

        Returns:
            The updated page object.
        """
        try:
            page = await self.client.pages.update(
                page_id=page_id,
                properties=properties,
            )
            logger.debug(f"Updated page {page_id}")
            return page
        except Exception as e:
            logger.error(f"Failed to update Notion page: {e}", exc_info=True)
            raise

    async def query_database(
        self,
        database_id: str,
        filter_obj: Optional[dict] = None,
        sorts: Optional[list] = None,
        page_size: int = 100,
    ) -> list[dict]:
        """
        Query a Notion database.

        Uses direct HTTP since the notion-client SDK removed databases.query.

        Args:
            database_id: The database to query.
            filter_obj: Optional filter object.
            sorts: Optional sort specifications.
            page_size: Number of results per page.

        Returns:
            List of matching pages.
        """
        try:
            results = []
            body: dict[str, Any] = {
                "page_size": min(page_size, 100),
            }
            if filter_obj:
                body["filter"] = filter_obj
            if sorts:
                body["sorts"] = sorts

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Notion-Version": NOTION_VERSION,
                "Content-Type": "application/json",
            }

            async with httpx.AsyncClient() as http:
                response = await http.post(
                    f"https://api.notion.com/v1/databases/{database_id}/query",
                    headers=headers,
                    json=body,
                    timeout=30.0,
                )
                response.raise_for_status()
                data = response.json()
                results.extend(data.get("results", []))

                # Handle pagination if needed
                while data.get("has_more") and len(results) < page_size:
                    body["start_cursor"] = data["next_cursor"]
                    response = await http.post(
                        f"https://api.notion.com/v1/databases/{database_id}/query",
                        headers=headers,
                        json=body,
                        timeout=30.0,
                    )
                    response.raise_for_status()
                    data = response.json()
                    results.extend(data.get("results", []))

            logger.debug(f"Queried database {database_id}, found {len(results)} results")
            return results[:page_size]

        except Exception as e:
            logger.error(f"Failed to query Notion database: {e}", exc_info=True)
            raise

    async def find_page_by_property(
        self,
        database_id: str,
        property_name: str,
        property_value: str,
    ) -> Optional[dict]:
        """
        Find a page by a text property value.

        Args:
            database_id: The database to search.
            property_name: The property to match.
            property_value: The value to find.

        Returns:
            The matching page or None.
        """
        filter_obj = {
            "property": property_name,
            "rich_text": {"equals": property_value},
        }
        results = await self.query_database(database_id, filter_obj, page_size=1)
        return results[0] if results else None
