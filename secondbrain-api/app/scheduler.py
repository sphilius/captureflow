"""
Scheduler for daily and weekly digests.

Uses APScheduler for in-process scheduling of digest generation and delivery.
"""
import logging
from datetime import datetime
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.ai.digest import DigestGenerator
from app.messaging.protocol import MessagingPlatform
from app.notion.databases import DatabaseService

logger = logging.getLogger(__name__)


# Map day abbreviations to cron day values
DAY_MAP = {
    "mon": "0",
    "tue": "1",
    "wed": "2",
    "thu": "3",
    "fri": "4",
    "sat": "5",
    "sun": "6",
}


class DigestScheduler:
    """
    Schedules and executes digest jobs.

    Runs daily and weekly digests at configured times, querying Notion
    for data, generating AI summaries, and sending via messaging platform.
    """

    def __init__(
        self,
        digest_generator: DigestGenerator,
        database: DatabaseService,
        messenger: MessagingPlatform,
        user_id: str,
        timezone: str = "America/Los_Angeles",
        daily_hour: int = 7,
        weekly_day: str = "sun",
        weekly_hour: int = 16,
    ):
        """
        Initialize digest scheduler.

        Args:
            digest_generator: Generator for creating digests.
            database: Database service for querying Notion.
            messenger: Messaging platform for sending digests.
            user_id: User ID to send DMs to.
            timezone: Timezone for scheduling.
            daily_hour: Hour to send daily digest (0-23).
            weekly_day: Day to send weekly review (mon-sun).
            weekly_hour: Hour to send weekly review (0-23).
        """
        self.digest = digest_generator
        self.database = database
        self.messenger = messenger
        self.user_id = user_id
        self.timezone = timezone
        self.daily_hour = daily_hour
        self.weekly_day = weekly_day
        self.weekly_hour = weekly_hour

        self.scheduler: Optional[AsyncIOScheduler] = None

    async def start(self) -> None:
        """Start the scheduler with configured jobs."""
        logger.info(
            f"Starting digest scheduler "
            f"(daily: {self.daily_hour}:00, "
            f"weekly: {self.weekly_day} {self.weekly_hour}:00, "
            f"tz: {self.timezone})"
        )

        self.scheduler = AsyncIOScheduler(timezone=self.timezone)

        # Daily digest job
        self.scheduler.add_job(
            self._run_daily_digest,
            CronTrigger(hour=self.daily_hour, minute=0, timezone=self.timezone),
            id="daily_digest",
            name="Daily Digest",
            replace_existing=True,
        )

        # Weekly review job
        day_of_week = DAY_MAP.get(self.weekly_day.lower(), "6")
        self.scheduler.add_job(
            self._run_weekly_review,
            CronTrigger(
                day_of_week=day_of_week,
                hour=self.weekly_hour,
                minute=0,
                timezone=self.timezone,
            ),
            id="weekly_review",
            name="Weekly Review",
            replace_existing=True,
        )

        self.scheduler.start()
        logger.info("Scheduler started with 2 jobs")

    async def stop(self) -> None:
        """Stop the scheduler."""
        if self.scheduler:
            self.scheduler.shutdown(wait=False)
            logger.info("Scheduler stopped")

    async def _run_daily_digest(self) -> None:
        """Execute daily digest job."""
        logger.info("Running daily digest job")
        start_time = datetime.now()

        try:
            # Query Notion for data
            projects = await self.database.get_active_projects(limit=20)
            people = await self.database.get_people_with_followups(limit=10)
            admin = await self.database.get_pending_admin_tasks(limit=10)

            # Generate digest
            digest_text = await self.digest.generate_daily_digest(
                projects=projects,
                people=people,
                admin=admin,
            )

            # Send to user
            await self.messenger.send_dm(self.user_id, digest_text)

            elapsed = (datetime.now() - start_time).total_seconds()
            logger.info(f"Daily digest sent successfully ({elapsed:.2f}s)")

        except Exception as e:
            logger.error(f"Daily digest failed: {e}", exc_info=True)
            await self._send_notion_error(e)

    async def _run_weekly_review(self) -> None:
        """Execute weekly review job."""
        logger.info("Running weekly review job")
        start_time = datetime.now()

        try:
            # Query Notion for data
            inbox_log = await self.database.get_recent_inbox_log(days=7, limit=50)
            projects = await self.database.get_active_projects(limit=30)

            # Generate review
            review_text = await self.digest.generate_weekly_review(
                inbox_log=inbox_log,
                projects=projects,
            )

            # Send to user
            await self.messenger.send_dm(self.user_id, review_text)

            elapsed = (datetime.now() - start_time).total_seconds()
            logger.info(f"Weekly review sent successfully ({elapsed:.2f}s)")

        except Exception as e:
            logger.error(f"Weekly review failed: {e}", exc_info=True)
            await self._send_notion_error(e)

    async def _send_notion_error(self, error: Exception) -> None:
        """Send helpful error message when Notion queries fail."""
        error_str = str(error).lower()

        # Check if it's a Notion permission/access error
        if "invalid request url" in error_str or "not found" in error_str or "unauthorized" in error_str:
            message = (
                "*Digest Failed: Notion Access Error*\n\n"
                "I couldn't query your Notion databases. This usually means the integration "
                "doesn't have access to one or more databases.\n\n"
                "*To fix this:*\n"
                "1. Open each database in Notion (People, Projects, Ideas, Admin, Inbox Log)\n"
                "2. Click the *...* menu in the top right\n"
                "3. Click *Connections* (or *Add connections*)\n"
                "4. Search for and add the *secondbrain* integration\n\n"
                "Do this for all 5 databases, then the next digest should work."
            )
        else:
            message = (
                f"*Digest Failed*\n\n"
                f"Error: {error}\n\n"
                "Check the logs for more details."
            )

        try:
            await self.messenger.send_dm(self.user_id, message)
        except Exception as e:
            logger.error(f"Failed to send error notification: {e}")

    async def trigger_daily_digest(self) -> None:
        """Manually trigger daily digest (for testing)."""
        await self._run_daily_digest()

    async def trigger_weekly_review(self) -> None:
        """Manually trigger weekly review (for testing)."""
        await self._run_weekly_review()
