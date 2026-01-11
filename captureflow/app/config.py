"""
Application configuration loaded from environment variables.
"""
from typing import Literal, Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # === Messaging Platform ===
    messaging_platform: Literal["slack", "discord", "telegram"] = "slack"

    # Slack-specific
    slack_bot_token: Optional[str] = None
    slack_app_token: Optional[str] = None
    slack_channel_id: Optional[str] = None
    slack_user_id: Optional[str] = None  # For DMs

    # === AI Provider ===
    ai_provider: Literal["anthropic", "openai"] = "anthropic"
    ai_model: str = "claude-3-5-haiku-20241022"

    anthropic_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None

    # === Notion ===
    notion_api_key: str
    notion_people_db_id: str
    notion_projects_db_id: str
    notion_ideas_db_id: str
    notion_admin_db_id: str
    notion_howto_db_id: str
    notion_inbox_log_db_id: str

    # === Scheduler ===
    daily_digest_hour: int = Field(default=7, ge=0, le=23)
    weekly_digest_day: Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"] = "sun"
    weekly_digest_hour: int = Field(default=16, ge=0, le=23)
    timezone: str = "America/Los_Angeles"

    # === Logging ===
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    log_dir: str = "./logs"

    @field_validator("slack_bot_token", "slack_app_token", "slack_channel_id")
    @classmethod
    def validate_slack_config(cls, v, info):
        # Validation happens in validate_platform_config
        return v

    def validate_platform_config(self) -> None:
        """Validate that required config exists for the selected platform."""
        if self.messaging_platform == "slack":
            missing = []
            if not self.slack_bot_token:
                missing.append("SLACK_BOT_TOKEN")
            if not self.slack_app_token:
                missing.append("SLACK_APP_TOKEN")
            if not self.slack_channel_id:
                missing.append("SLACK_CHANNEL_ID")
            if missing:
                raise ValueError(
                    f"Slack platform requires: {', '.join(missing)}"
                )
        elif self.messaging_platform == "discord":
            raise NotImplementedError("Discord adapter not yet implemented")
        elif self.messaging_platform == "telegram":
            raise NotImplementedError("Telegram adapter not yet implemented")

    def validate_ai_config(self) -> None:
        """Validate that required config exists for the selected AI provider."""
        if self.ai_provider == "anthropic" and not self.anthropic_api_key:
            raise ValueError("Anthropic provider requires ANTHROPIC_API_KEY")
        if self.ai_provider == "openai" and not self.openai_api_key:
            raise ValueError("OpenAI provider requires OPENAI_API_KEY")

    def validate_all(self) -> "Settings":
        """Run all validations. Call this after loading settings."""
        self.validate_platform_config()
        self.validate_ai_config()
        return self


def get_settings() -> Settings:
    """Load and validate settings from environment."""
    settings = Settings()
    return settings.validate_all()
