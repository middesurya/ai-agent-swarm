"""Configuration for AI Agent Swarm using pydantic-settings."""

from __future__ import annotations

import re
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
    max_turns: int = Field(default=30, description="Max agentic turns per stage")
    max_budget_usd: float = Field(default=2.0, description="Max budget for entire pipeline run")

    # Retry settings
    max_retries: int = Field(default=2, description="Max retries per stage on failure")
    retry_delay_base: float = Field(default=2.0, description="Base delay in seconds for exponential backoff")

    # Evaluation / self-improvement
    enable_evaluation: bool = Field(default=False, description="Run evaluator agent after pipeline")
    brand_voice_file: Path | None = Field(default=None, description="Path to brand voice/style guide file")

    # Permission mode for SDK calls
    permission_mode: Literal["default", "acceptEdits", "plan", "bypassPermissions"] = Field(
        default="bypassPermissions",
        description="Permission mode for agent tool usage",
    )

    def get_agent_model(self, agent_name: str) -> str:
        """Get the model for a specific agent, falling back to the default."""
        override = getattr(self, f"{agent_name}_model", None)
        return override if override is not None else self.model

    @staticmethod
    def save_to_env(key: str, value: str, env_path: Path = Path(".env")) -> None:
        """Update or add a KEY=VALUE pair in the .env file."""
        env_path = Path(env_path)
        lines: list[str] = []
        found = False

        if env_path.exists():
            lines = env_path.read_text(encoding="utf-8").splitlines(keepends=True)
            pattern = re.compile(rf"^{re.escape(key)}\s*=", re.IGNORECASE)
            for i, line in enumerate(lines):
                if pattern.match(line):
                    lines[i] = f"{key}={value}\n"
                    found = True
                    break

        if not found:
            lines.append(f"{key}={value}\n")

        env_path.write_text("".join(lines), encoding="utf-8")
