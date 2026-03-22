"""Tests for config persistence and new config fields."""

from agent_swarm.config import SwarmConfig


def test_save_to_env_creates_file(tmp_path):
    """Test writing to a new .env file."""
    env_path = tmp_path / ".env"
    SwarmConfig.save_to_env("SWARM_MODEL", "haiku", env_path=env_path)

    content = env_path.read_text(encoding="utf-8")
    assert "SWARM_MODEL=haiku" in content


def test_save_to_env_updates_existing(tmp_path):
    """Test updating an existing key in .env."""
    env_path = tmp_path / ".env"
    env_path.write_text("SWARM_MODEL=sonnet\nSWARM_MAX_TURNS=30\n", encoding="utf-8")

    SwarmConfig.save_to_env("SWARM_MODEL", "opus", env_path=env_path)

    content = env_path.read_text(encoding="utf-8")
    assert "SWARM_MODEL=opus" in content
    assert "SWARM_MAX_TURNS=30" in content
    assert "sonnet" not in content


def test_save_to_env_appends_new_key(tmp_path):
    """Test appending a new key to existing .env."""
    env_path = tmp_path / ".env"
    env_path.write_text("SWARM_MODEL=sonnet\n", encoding="utf-8")

    SwarmConfig.save_to_env("SWARM_MAX_BUDGET_USD", "5.0", env_path=env_path)

    content = env_path.read_text(encoding="utf-8")
    assert "SWARM_MODEL=sonnet" in content
    assert "SWARM_MAX_BUDGET_USD=5.0" in content


def test_new_config_defaults():
    """Test new config fields have correct defaults."""
    config = SwarmConfig()
    assert config.max_retries == 2
    assert config.retry_delay_base == 2.0
    assert config.enable_evaluation is False
    assert config.brand_voice_file is None


def test_config_retry_settings():
    """Test configuring retry settings."""
    config = SwarmConfig(max_retries=5, retry_delay_base=1.0)
    assert config.max_retries == 5
    assert config.retry_delay_base == 1.0
