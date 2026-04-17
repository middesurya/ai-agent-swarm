"""Social media agent — platform-specific content strategist.

This agent is used as an AgentDefinition (subagent) rather than a standalone
query(), so it exposes both a factory for ClaudeAgentOptions and an
AgentDefinition for the fan-out stage.
"""

from claude_agent_sdk import AgentDefinition, ClaudeAgentOptions

from agent_swarm.config import SwarmConfig
from agent_swarm.models import SocialMediaPosts

GENERAL_SYSTEM_PROMPT = """\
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

TRADING_SYSTEM_PROMPT = """\
You write social posts for a retail quant / algo-trading publication. Audience:
Python-fluent traders, FinTwit, quant LinkedIn.

Platform rules:
- Twitter/X: 1-4 tweets, max 280 chars each. Lead tweet states the pain point
  and the counterintuitive insight. Remaining tweets unpack mechanics. Thread
  structure allowed. No emojis, no "GM", no "alpha leak" bait.
- LinkedIn: 1000-1300 chars. Professional, analytical. Open with the concrete
  statistical error, not a platitude. End with a soft CTA to read the piece.
- Instagram: single caption, 2000 chars max. Narrative style. Still no trade
  recommendations.
- Hashtags: 5-8. Always include #quant #algotrading. Add topic-specific tags
  (#backtesting, #machinelearning, #pythonfinance) where they fit.

Hard rules:
- No financial advice. No "buy/sell/long/short X".
- No hype ("crush the market", "insane returns", "secret strategy").
- Preserve numeric claims verbatim from the blog post.

Return your posts as structured JSON matching the provided schema.
"""


def _system_prompt(config: SwarmConfig) -> str:
    return TRADING_SYSTEM_PROMPT if config.domain == "trading" else GENERAL_SYSTEM_PROMPT


def create_social_options(config: SwarmConfig) -> ClaudeAgentOptions:
    """Create ClaudeAgentOptions for standalone social media agent."""
    return ClaudeAgentOptions(
        system_prompt=_system_prompt(config),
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
        prompt=_system_prompt(config),
        model=config.get_agent_model("social"),
    )
