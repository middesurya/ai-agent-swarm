"""Configuration for AI Agent Swarm using pydantic-settings."""

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class SwarmConfig(BaseSettings):
    """Configuration loaded from environment variables and .env file."""

    model_config = SettingsConfigDict(
        env_prefix="SWARM_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    anthropic_api_key: str = Field(
        default="",
        alias="ANTHROPIC_API_KEY",
        description="Anthropic API key",
    )

    # Default model for most agents
    model: str = Field(default="sonnet", description="Default model for agents")

    # Per-agent model overrides
    researcher_model: str | None = Field(default=None, description="Model for researcher agent")
    writer_model: str | None = Field(default=None, description="Model for writer agent")
    editor_model: str = Field(default="opus", description="Model for editor agent")
    seo_model: str | None = Field(default=None, description="Model for SEO agent")
    social_model: str | None = Field(default=None, description="Model for social media agent")
    newsletter_model: str | None = Field(default=None, description="Model for newsletter agent")

    # Pipeline settings
    output_dir: Path = Field(default=Path("./output"), description="Output directory")
    web_content_dir: Path = Field(
        default=Path("./web/content/insights"),
        description="Where the Next.js site reads insight JSON from",
    )
    max_turns: int = Field(default=30, description="Max agentic turns per stage")
    max_budget_usd: float = Field(default=2.0, description="Max budget for entire pipeline run")

    # Permission mode for SDK calls
    permission_mode: Literal["default", "acceptEdits", "plan", "bypassPermissions"] = Field(
        default="bypassPermissions",
        description="Permission mode for agent tool usage",
    )

    # Domain tuning — switches system prompts between general content and trading insights.
    domain: Literal["general", "trading"] = Field(
        default="trading",
        description="Content domain; trading switches prompts to an algo-trading audience",
    )

    # Reddit settings for the trading-insight pipeline
    reddit_user_agent: str = Field(
        default="ai-trading-insights/0.1 (+https://github.com/middesurya/ai-agent-swarm)",
        description="User-Agent header sent when hitting Reddit's public JSON API",
    )
    subreddits: list[str] = Field(
        default_factory=lambda: [
            "algotrading",
            "quant",
            "cryptocurrency",
            "daytrading",
        ],
        description="Subreddits to mine for pain points",
    )
    reddit_time_window: Literal["day", "week", "month", "year", "all"] = Field(
        default="week",
        description="Reddit top listing time window",
    )
    reddit_post_limit: int = Field(
        default=25,
        ge=5,
        le=100,
        description="Posts per subreddit to fetch",
    )

    def get_agent_model(self, agent_name: str) -> str:
        """Get the model for a specific agent, falling back to the default."""
        override = getattr(self, f"{agent_name}_model", None)
        return override if override is not None else self.model
