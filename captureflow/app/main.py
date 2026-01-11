"""
CaptureFlow - Main entry point.

Starts the Slack Socket Mode handler, scheduler, and health endpoint.
"""
import asyncio
import logging
import signal
import sys
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI
import uvicorn

from app.config import get_settings, Settings
from app.logging_setup import setup_logging, get_logger
from app.ai.classifier import Classifier
from app.ai.digest import DigestGenerator
from app.ai.factory import get_ai_provider
from app.core.capture import CaptureService
from app.core.fix import FixService
from app.messaging.factory import get_messaging_platform
from app.messaging.protocol import IncomingMessage, MessagingPlatform
from app.notion.client import NotionClient
from app.notion.databases import DatabaseService
from app.scheduler import DigestScheduler

logger: Optional[logging.Logger] = None

# Global services (for graceful shutdown)
messenger: Optional[MessagingPlatform] = None
scheduler: Optional[DigestScheduler] = None


def create_notion_client(settings: Settings) -> NotionClient:
    """Create and configure Notion client."""
    return NotionClient(
        api_key=settings.notion_api_key,
        people_db_id=settings.notion_people_db_id,
        projects_db_id=settings.notion_projects_db_id,
        ideas_db_id=settings.notion_ideas_db_id,
        admin_db_id=settings.notion_admin_db_id,
        howto_db_id=settings.notion_howto_db_id,
        inbox_log_db_id=settings.notion_inbox_log_db_id,
    )


async def run_services(settings: Settings) -> None:
    """Initialize and run all services."""
    global messenger, scheduler, logger

    logger = get_logger(__name__)
    logger.info("Initializing services...")

    # Create AI provider
    ai_provider = get_ai_provider(settings)

    # Create Notion client and database service
    notion = create_notion_client(settings)
    database = DatabaseService(notion)

    # Create messaging platform
    messenger = get_messaging_platform(settings)

    # Create services
    classifier = Classifier(ai_provider)
    capture_service = CaptureService(classifier, database, messenger)
    fix_service = FixService(classifier, database, messenger)

    # Register message handlers
    async def handle_message(msg: IncomingMessage) -> None:
        """Route incoming messages to appropriate handler."""
        await capture_service.handle_capture(msg)

    async def handle_thread_reply(msg: IncomingMessage) -> None:
        """Route thread replies to fix handler if applicable."""
        if fix_service.is_fix_command(msg.text):
            await fix_service.handle_fix(msg)
        # Ignore non-fix thread replies

    messenger.on_message(handle_message)
    messenger.on_thread_reply(handle_thread_reply)

    # Create digest scheduler
    digest_generator = DigestGenerator(ai_provider)
    scheduler = DigestScheduler(
        digest_generator=digest_generator,
        database=database,
        messenger=messenger,
        user_id=settings.slack_user_id or "",
        timezone=settings.timezone,
        daily_hour=settings.daily_digest_hour,
        weekly_day=settings.weekly_digest_day,
        weekly_hour=settings.weekly_digest_hour,
    )

    # Start services
    logger.info("Starting services...")
    await asyncio.gather(
        messenger.start(),
        scheduler.start(),
    )


async def shutdown() -> None:
    """Gracefully shutdown services."""
    global messenger, scheduler, logger

    if logger:
        logger.info("Shutting down services...")

    tasks = []
    if messenger:
        tasks.append(messenger.stop())
    if scheduler:
        tasks.append(scheduler.stop())

    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)

    if logger:
        logger.info("Shutdown complete")


# FastAPI app for health checks
@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan for startup/shutdown."""
    yield
    await shutdown()


api = FastAPI(
    title="CaptureFlow API",
    description="Self-hosted personal knowledge capture system",
    version="1.0.0",
    lifespan=lifespan,
)


@api.get("/health")
async def health_check():
    """Health check endpoint for Docker."""
    return {
        "status": "healthy",
        "messenger": messenger.platform_name if messenger else "not started",
        "scheduler": "running" if scheduler and scheduler.scheduler else "not started",
    }


@api.post("/digest/daily")
async def trigger_daily_digest():
    """Manually trigger daily digest (for testing)."""
    if scheduler:
        await scheduler.trigger_daily_digest()
        return {"status": "triggered"}
    return {"status": "error", "message": "Scheduler not running"}


@api.post("/digest/weekly")
async def trigger_weekly_review():
    """Manually trigger weekly review (for testing)."""
    if scheduler:
        await scheduler.trigger_weekly_review()
        return {"status": "triggered"}
    return {"status": "error", "message": "Scheduler not running"}


async def main() -> None:
    """Main entry point."""
    # Load settings
    try:
        settings = get_settings()
    except Exception as e:
        print(f"Configuration error: {e}")
        sys.exit(1)

    # Setup logging
    setup_logging(
        log_level=settings.log_level,
        log_dir=settings.log_dir,
        app_name="captureflow",
    )

    global logger
    logger = get_logger(__name__)
    logger.info("CaptureFlow starting...")
    logger.info(f"Platform: {settings.messaging_platform}")
    logger.info(f"AI Provider: {settings.ai_provider} ({settings.ai_model})")

    # Check if port is available before starting
    import socket
    port = 9147  # Uncommon port for CaptureFlow API
    logger.info(f"Health API will be available at http://localhost:{port}")
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("0.0.0.0", port))
    except OSError as e:
        logger.error(f"Port {port} is already in use. Please stop the other service or change the port.")
        sys.exit(1)

    # Run services and API server concurrently
    try:
        # Start the main services in background
        services_task = asyncio.create_task(run_services(settings))

        # Give services a moment to start
        await asyncio.sleep(1)

        # Run the health API server
        config = uvicorn.Config(
            api,
            host="0.0.0.0",
            port=port,
            log_level="warning",
        )
        server = uvicorn.Server(config)

        # Run both
        await asyncio.gather(
            services_task,
            server.serve(),
        )
    except KeyboardInterrupt:
        logger.info("Interrupted by user (Ctrl+C)")
    except asyncio.CancelledError:
        logger.info("Tasks cancelled, shutting down...")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
    finally:
        await shutdown()
        logger.info("Goodbye!")


if __name__ == "__main__":
    asyncio.run(main())
