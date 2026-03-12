"""Tests for agent definitions."""

from claude_agent_sdk import AgentDefinition, ClaudeAgentOptions

from agent_swarm.agents.editor import create_editor_options
from agent_swarm.agents.newsletter import (
    create_newsletter_agent_definition,
    create_newsletter_options,
)
from agent_swarm.agents.researcher import create_researcher_options
from agent_swarm.agents.seo_optimizer import create_seo_options
from agent_swarm.agents.social_media import (
    create_social_agent_definition,
    create_social_options,
)
from agent_swarm.agents.writer import create_writer_options
from agent_swarm.config import SwarmConfig


def _default_config():
    return SwarmConfig()


def test_researcher_options():
    opts = create_researcher_options(_default_config())
    assert isinstance(opts, ClaudeAgentOptions)
    assert opts.output_format is not None
    assert opts.output_format["type"] == "json_schema"
    assert "WebSearch" in opts.allowed_tools


def test_writer_options():
    opts = create_writer_options(_default_config())
    assert isinstance(opts, ClaudeAgentOptions)
    assert opts.output_format["type"] == "json_schema"


def test_editor_uses_opus_by_default():
    opts = create_editor_options(_default_config())
    assert opts.model == "opus"


def test_seo_options():
    opts = create_seo_options(_default_config())
    assert "WebSearch" in opts.allowed_tools


def test_social_standalone_and_subagent():
    config = _default_config()
    opts = create_social_options(config)
    assert isinstance(opts, ClaudeAgentOptions)

    agent_def = create_social_agent_definition(config)
    assert isinstance(agent_def, AgentDefinition)
    assert agent_def.description


def test_newsletter_standalone_and_subagent():
    config = _default_config()
    opts = create_newsletter_options(config)
    assert isinstance(opts, ClaudeAgentOptions)

    agent_def = create_newsletter_agent_definition(config)
    assert isinstance(agent_def, AgentDefinition)


def test_model_override():
    config = SwarmConfig(researcher_model="haiku")
    opts = create_researcher_options(config)
    assert opts.model == "haiku"
