# Second Brain API

Self-hosted personal knowledge capture system. Captures thoughts from Slack, classifies them with AI, and files them to Notion.

## Features

- **Slack capture**: Post a thought, get it automatically classified and filed
- **AI classification**: Uses Claude or GPT to categorize into People, Projects, Ideas, or Admin
- **Notion storage**: Records filed to appropriate databases with extracted metadata
- **Fix command**: Reply "fix: people" to correct misclassifications
- **Daily digest**: Morning summary of priorities and follow-ups
- **Weekly review**: Sunday analysis of patterns and open loops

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
2. Create 5 databases: People, Projects, Ideas, Admin, Inbox Log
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
- `NOTION_API_KEY` and all 5 database IDs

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

- `GET /health` - Health check
- `POST /digest/daily` - Manually trigger daily digest
- `POST /digest/weekly` - Manually trigger weekly review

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

## License

MIT
