# CLAUDE.md - AI Assistant Guide for CaptureFlow

This document provides essential context for AI assistants working on the CaptureFlow codebase.

## Project Overview

**CaptureFlow** is a self-hosted personal knowledge capture system that:
1. Receives messages from Slack (Socket Mode)
2. Classifies them using AI (Claude or GPT)
3. Files them to appropriate Notion databases
4. Supports corrections via "fix:" commands
5. Generates daily/weekly digest summaries

**Key Insight:** This is an implementation of Nate Jones' "Second Brain" concept, replacing Zapier with a Python server for better extensibility and privacy.

## Quick Reference

### Running the Application
```bash
# With Docker (recommended)
cd captureflow && docker compose up -d

# Without Docker
cd captureflow && pip install -r requirements.txt && python -m app.main

# View logs
docker compose logs -f
```

### Key Ports
- **9147**: Health API and manual digest triggers

### Testing (not yet implemented)
```bash
cd captureflow && pytest
```

### Code Quality
```bash
cd captureflow
black app/        # Format code
ruff check app/   # Lint
mypy app/         # Type check
```

## Codebase Structure

```
captureflow/
└── captureflow/                 # Main application directory
    └── app/                     # Python source code
        ├── main.py              # Entry point - FastAPI server setup
        ├── config.py            # Pydantic settings from .env
        ├── logging_setup.py     # Centralized logging configuration
        ├── scheduler.py         # APScheduler for digest jobs
        ├── ai/                  # AI provider implementations
        │   ├── protocol.py      # AIProvider abstract protocol
        │   ├── factory.py       # get_ai_provider() factory
        │   ├── classifier.py    # Classifier service
        │   ├── digest.py        # DigestGenerator service
        │   ├── prompts.py       # Prompt templates (TODO: externalize)
        │   ├── anthropic_adapter.py   # Claude implementation
        │   └── openai_adapter.py      # GPT implementation
        ├── messaging/           # Messaging platform implementations
        │   ├── protocol.py      # MessagingPlatform abstract protocol
        │   ├── factory.py       # get_messaging_platform() factory
        │   └── slack/
        │       └── adapter.py   # Slack Socket Mode implementation
        ├── core/                # Business logic
        │   ├── models.py        # Domain models (dataclasses & enums)
        │   ├── capture.py       # CaptureService - main flow
        │   └── fix.py           # FixService - correction handling
        └── notion/              # Notion integration
            ├── client.py        # NotionClient wrapper
            └── databases.py     # DatabaseService - record operations
```

## Architecture Patterns

### Factory Pattern for Plugins
The codebase uses factories to instantiate platform-specific implementations:

```python
# AI Provider
from app.ai.factory import get_ai_provider
provider = get_ai_provider(settings)  # Returns AnthropicProvider or OpenAIProvider

# Messaging Platform
from app.messaging.factory import get_messaging_platform
messenger = get_messaging_platform(settings)  # Returns SlackAdapter
```

### Protocol-Based Abstractions
New implementations should follow the defined protocols:

```python
# app/ai/protocol.py
class AIProvider(Protocol):
    provider_name: str
    async def classify(self, message: str) -> ClassificationResult: ...
    async def generate_digest(self, items: list[dict]) -> str: ...

# app/messaging/protocol.py
class MessagingPlatform(Protocol):
    platform_name: str
    async def start(self) -> None: ...
    async def stop(self) -> None: ...
    async def send_message(self, channel: str, text: str) -> None: ...
    def on_message(self, handler: Callable) -> None: ...
    def on_thread_reply(self, handler: Callable) -> None: ...
```

### Service Layer Pattern
Business logic is encapsulated in services:

- **CaptureService** (`app/core/capture.py`): Orchestrates message → classify → file → confirm
- **FixService** (`app/core/fix.py`): Handles "fix: [category]" corrections
- **DatabaseService** (`app/notion/databases.py`): Notion CRUD operations
- **DigestGenerator** (`app/ai/digest.py`): AI-powered summaries

## Domain Models

### Classification Destinations
```python
class Destination(str, Enum):
    PEOPLE = "people"       # Contacts, relationship notes
    PROJECTS = "projects"   # Active work items
    IDEAS = "ideas"         # Future possibilities
    ADMIN = "admin"         # Tasks, to-dos
    HOWTO = "howto"         # Procedures, instructions
    NEEDS_REVIEW = "needs_review"  # Low confidence classifications
```

### Key Data Classes (in `app/core/models.py`)
- `ClassificationResult`: AI classification output with confidence score
- `PeopleRecord`, `ProjectRecord`, `IdeaRecord`, `AdminRecord`, `HowToRecord`: Database record types
- `InboxLogRecord`: Audit trail for all captures
- `NotionRecord`: Result from creating a Notion page

## Configuration

### Environment Variables
All configuration is via environment variables (see `.env.example`):

```bash
# Platform selection
MESSAGING_PLATFORM=slack      # Future: discord, telegram
AI_PROVIDER=anthropic         # or: openai

# Slack credentials
SLACK_BOT_TOKEN=xoxb-...
SLACK_APP_TOKEN=xapp-...
SLACK_CHANNEL_ID=C...
SLACK_USER_ID=U...            # For DM digests

# AI credentials
ANTHROPIC_API_KEY=sk-ant-...
AI_MODEL=claude-3-5-haiku-20241022

# Notion credentials
NOTION_API_KEY=secret_...
NOTION_PEOPLE_DB_ID=...
NOTION_PROJECTS_DB_ID=...
NOTION_IDEAS_DB_ID=...
NOTION_ADMIN_DB_ID=...
NOTION_HOWTO_DB_ID=...
NOTION_INBOX_LOG_DB_ID=...
```

### Settings Access
```python
from app.config import get_settings
settings = get_settings()  # Loads and validates from environment
```

## Key Workflows

### Message Capture Flow
```
1. User posts to Slack channel
2. SlackAdapter receives via Socket Mode
3. CaptureService.handle_capture() called
4. Classifier.classify() sends to AI, parses JSON response
5. DatabaseService creates record in appropriate database
6. DatabaseService logs to Inbox Log
7. SlackAdapter replies with confirmation
```

### Fix Command Flow
```
1. User replies in thread: "fix: projects"
2. SlackAdapter detects thread reply
3. FixService.is_fix_command() returns True
4. FixService.handle_fix() parses target category
5. DatabaseService updates Inbox Log status
6. SlackAdapter confirms correction
```

### Digest Flow
```
1. APScheduler triggers at configured time
2. DigestGenerator queries Notion for recent items
3. AI generates summary
4. SlackAdapter sends DM to user
```

## Development Guidelines

### Adding a New AI Provider
1. Create `app/ai/newprovider_adapter.py`
2. Implement `AIProvider` protocol from `app/ai/protocol.py`
3. Add to factory in `app/ai/factory.py`
4. Add provider config to `app/config.py`

### Adding a New Messaging Platform
1. Create `app/messaging/newplatform/adapter.py`
2. Implement `MessagingPlatform` protocol from `app/messaging/protocol.py`
3. Add to factory in `app/messaging/factory.py`
4. Add platform config to `app/config.py`

### Adding a New Notion Database
1. Add database ID to `app/config.py` Settings
2. Add record dataclass to `app/core/models.py`
3. Add destination to `Destination` enum
4. Add create method to `DatabaseService` in `app/notion/databases.py`
5. Update classifier prompts in `app/ai/prompts.py`

### Code Style
- **Formatter:** Black (88 char line length)
- **Linter:** Ruff
- **Type Checker:** MyPy (strict mode)
- **Python Version:** 3.11+

## Common Tasks

### View Health Status
```bash
curl http://localhost:9147/health
```

### Trigger Manual Digest
```bash
curl -X POST http://localhost:9147/digest/daily
curl -X POST http://localhost:9147/digest/weekly
```

### Check Docker Logs
```bash
docker compose logs -f captureflow
```

### Rebuild Container
```bash
docker compose down && docker compose build && docker compose up -d
```

## Known Issues and TODOs

### High Priority
- **No tests**: Need unit tests for classifier, services
- **No retry logic**: API failures cause data loss
- **Hardcoded prompts**: Should externalize to YAML/JSON

### Not Yet Implemented
- Discord adapter (protocol ready)
- Telegram adapter (protocol ready)
- Ollama/local LLM adapter (protocol ready)

## File Locations for Common Changes

| Task | File(s) |
|------|---------|
| Change classification prompts | `app/ai/prompts.py` |
| Add new destination category | `app/core/models.py`, `app/ai/prompts.py`, `app/notion/databases.py` |
| Modify Notion record fields | `app/core/models.py`, `app/notion/databases.py` |
| Change confidence threshold | `app/core/models.py` (line 53: `self.confidence < 0.6`) |
| Add API endpoint | `app/main.py` |
| Change scheduler times | `app/config.py` (default values), `.env` (runtime) |
| Modify logging | `app/logging_setup.py` |

## Testing Strategy (Future)

Tests should be organized as:
```
tests/
├── conftest.py          # Shared fixtures
├── unit/
│   ├── test_classifier.py
│   ├── test_capture.py
│   ├── test_fix.py
│   └── test_models.py
└── integration/
    ├── test_notion_mock.py
    └── test_slack_mock.py
```

Key fixtures needed:
- Mock AI provider returning predictable classifications
- Mock Notion client recording calls
- Mock Slack adapter capturing sent messages

## API Reference

### Endpoints
| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check for Docker |
| POST | `/digest/daily` | Trigger daily digest manually |
| POST | `/digest/weekly` | Trigger weekly review manually |

### Notion Database Schema
See `README.md` for full schema of all 6 databases.

## Troubleshooting

### Bot Not Responding to Messages
1. Check Slack Socket Mode is enabled
2. Verify `SLACK_APP_TOKEN` has `connections:write` scope
3. Check `SLACK_CHANNEL_ID` matches monitored channel
4. Review logs: `docker compose logs -f`

### Classification Failures
1. Check AI API key is valid
2. Review prompts in `app/ai/prompts.py`
3. Check AI provider logs for error responses

### Notion Record Creation Failures
1. Verify database IDs are correct
2. Check integration has access to all databases
3. Verify database schema matches expected properties

---

*This guide is maintained for AI assistants working on the CaptureFlow codebase. Update when making significant architectural changes.*
