"""Social media agent — platform-specific content strategist.

This agent is used as an AgentDefinition (subagent) rather than a standalone
query(), so it exposes both a factory for ClaudeAgentOptions and an
AgentDefinition for the fan-out stage.
"""

from claude_agent_sdk import AgentDefinition, ClaudeAgentOptions

from agent_swarm.config import SwarmConfig
from agent_swarm.models import SocialMediaPosts

SYSTEM_PROMPT = """\
You are a social media strategist who creates platform-specific content from
blog posts. You understand the unique voice, format, and audience of each
platform.

Platform guidelines:
- **Twitter/X**: 1-3 tweets, max 280 chars each. Punchy, conversational.
  Use threads for complex topics. Include a hook in the first tweet.
- **LinkedIn**: Professional tone, 1300 chars max. Lead with a bold statement
  or question. Include a call to action. Format with line breaks for readability.
- **Instagram**: Visual storytelling caption. Conversational, personal tone.
  Include a call to action. 2200 chars max.
- **Hashtags**: 5-10 relevant hashtags mixing popular and niche tags.

Adapt the tone and angle for each platform while maintaining the core message.
Return your posts as structured JSON matching the provided schema.
"""


def create_social_options(config: SwarmConfig) -> ClaudeAgentOptions:
    """Create ClaudeAgentOptions for standalone social media agent."""
    return ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        model=config.get_agent_model("social"),
        max_turns=config.max_turns,
        permission_mode=config.permission_mode,
        output_format={
            "type": "json_schema",
            "schema": SocialMediaPosts.model_json_schema(),
        },
    )


def create_social_agent_definition(config: SwarmConfig) -> AgentDefinition:
    """Create an AgentDefinition for use as a subagent in fan-out."""
    return AgentDefinition(
        description="Creates platform-specific social media posts from blog content",
        prompt=SYSTEM_PROMPT,
        model=config.get_agent_model("social"),
    )
