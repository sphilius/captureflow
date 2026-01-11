# CaptureFlow

Self-hosted personal knowledge capture system. Captures thoughts from Slack (or a messaging platform), classifies them with AI, and files them to Notion. This is an adaptation of the great post from Nate Jones'  "Second Brain" concept [Why every system you've tried has failed + grab the 90-minute guide to one that won't|https://natesnewsletter.substack.com/p/grab-the-system-that-closes-open] with some changes, like replacing Zapier with a Python server to make it extensible, more private-oriented and maintainable.

## Features

- **Slack capture**: Post a thought, get it automatically classified and filed
- **AI classification**: Uses Claude, GPT or your private LLM to categorize into People, Projects, Ideas, or Admin
- **Notion storage**: Records filed to appropriate databases with extracted metadata
- **Fix command**: Reply "fix: people" to correct misclassifications
- **Daily digest**: Morning summary of priorities and follow-ups
- **Weekly review**: Sunday analysis of patterns and open loops

## Principles
 This project aims to following the principles Nate lays out in his post

- Principle 1: Reduce the human's job to one reliable behavior.
- Principle 2: Separate memory from compute from interface.
- Principle 3: Treat prompts like APIs, not like creative writing.
- Principle 4: Build trust mechanisms, not just capabilities.
- Principle 5: Default to safe behavior when uncertain.
- Principle 6: Make outputs small, frequent, and actionable.
- Principle 7: Use "next action" as the unit of execution.
- Principle 8: Prefer routing over organizing.
- Principle 9: Keep categories and fields painfully small.
- Principle 10: Design for restart, not perfection.
- Principle 11: Build one workflow, then attach modules.
- Principle 12: Optimize for maintainability over cleverness.

## Quick Start

### 1. Prerequisites

- Python 3.11+
- Slack workspace with admin access
- Notion account with integration
- Anthropic or OpenAI API key

### 2. Slack App Setup

1. Go to https://api.slack.com/apps and create a new app
2. Enable **Socket Mode** and generate an App-Level Token with `connections:write` scope
3. Add **Bot Token Scopes**: `channels:history`, `channels:read`, `chat:write`, `im:write`
4. Enable **Event Subscriptions** and subscribe to `message.channels`
5. Install to your workspace

### 3. Notion Setup

1. Create a Notion integration at https://www.notion.so/my-integrations
2. Create 6 databases: People, Projects, Ideas, Admin, HowTo, Inbox Log
3. Share each database with your integration
4. Copy each database ID from the URL

### 4. Configuration

```bash
cp .env.example .env
# Edit .env with your credentials
```

Required environment variables:
- `SLACK_BOT_TOKEN`: Bot OAuth token (xoxb-...)
- `SLACK_APP_TOKEN`: App-level token (xapp-...)
- `SLACK_CHANNEL_ID`: Channel to monitor
- `SLACK_USER_ID`: Your user ID (for DMs)
- `ANTHROPIC_API_KEY` or `OPENAI_API_KEY`
- `NOTION_API_KEY` and all 6 database IDs

### 5. Run

**With Docker (recommended):**
```bash
docker compose up -d
```

**Without Docker:**
```bash
pip install -r requirements.txt
python -m app.main
```

### 6. Test

Post a message to your Slack channel. The bot should reply with a classification.

## API Endpoints

All endpoints are served on port `9147`.

- `GET /health` - Health check
- `POST /digest/daily` - Manually trigger daily digest
- `POST /digest/weekly` - Manually trigger weekly review

```bash
# Examples
curl http://localhost:9147/health
curl -X POST http://localhost:9147/digest/daily
```

## Architecture

```
Slack (Socket Mode)
       │
       ▼
   FastAPI Server
       │
   ┌───┴───┐
   ▼       ▼
Classifier  Notion
 (Claude)   (API)
       │
       ▼
   Slack Reply
```

## Database Schema

### People
- Name (title)
- Context (text)
- Follow-ups (text)
- Last Touched (date)
- Tags (multi-select)

### Projects
- Name (title)
- Status (select): Active, Waiting, Blocked, Someday, Done
- Next Action (text)
- Notes (text)
- Last Touched (date)
- Tags (multi-select)

### Ideas
- Name (title)
- One-Liner (text)
- Notes (text)
- Last Touched (date)
- Tags (multi-select)

### Admin
- Name (title)
- Due Date (date)
- Status (select): Todo, Done
- Notes (text)
- Created (date)

### HowTo
- Name (title)
- Steps (text)
- Tags (multi-select)
- Source (text)
- Last Touched (date)

### Inbox Log
- Original Text (title)
- Filed To (select)
- Destination Name (text)
- Destination URL (url)
- Confidence (number)
- Status (select): Filed, Needs Review, Fixed
- Created (date)
- Slack Thread TS (text)
- Notion Record ID (text)

## Extending

### Adding a new messaging platform

Implement the `MessagingPlatform` protocol in `app/messaging/protocol.py`:

```python
class DiscordAdapter(MessagingPlatform):
    platform_name = "discord"
    # ... implement required methods
```

### Adding a new AI provider

Implement the `AIProvider` protocol in `app/ai/protocol.py`:

```python
class OllamaProvider(AIProvider):
    provider_name = "ollama"
    # ... implement required methods
```

## TODO / Future Improvements

### High Priority
- [ ] Externalize prompts to config files (YAML/JSON) with `PROMPTS_CONFIG_PATH` env variable for custom overrides
- [ ] Add rate limiting to prevent API abuse
- [ ] Implement retry logic with exponential backoff for Notion/AI API failures
- [ ] Add unit tests for core classification and routing logic
- [ ] Create a Notion database template that can be duplicated

### Medium Priority
- [ ] Add Discord adapter for `MessagingPlatform`
- [ ] Add Telegram adapter for `MessagingPlatform`
- [ ] Add Ollama/local LLM adapter for `AIProvider`
- [ ] Implement confidence threshold as configurable setting
- [ ] Add support for multiple capture channels
- [ ] Create web UI for viewing/managing captures

### Low Priority / Nice to Have
- [ ] Add voice message transcription (Slack audio → text → classify)
- [ ] Implement email forwarding to Slack for capture
- [ ] Add calendar integration for Admin tasks with due dates
- [ ] Create mobile-friendly progressive web app
- [ ] Add support for attachments/images in captures
- [ ] Implement search across all Notion databases
- [ ] Add analytics dashboard for capture patterns

### Technical Debt
- [ ] Add comprehensive error handling for all edge cases
- [ ] Implement structured logging with correlation IDs
- [ ] Add OpenTelemetry tracing for debugging
- [ ] Create integration tests with mock Notion/Slack APIs
- [ ] Add pre-commit hooks for linting and formatting

## License

MIT
