"""Researcher agent — expert research analyst."""

from claude_agent_sdk import ClaudeAgentOptions

from agent_swarm.config import SwarmConfig
from agent_swarm.models import ResearchResult

SYSTEM_PROMPT = """\
You are an expert research analyst. Your job is to thoroughly research a given topic.

Your process:
1. Search multiple authoritative sources for information
2. Find relevant statistics, data points, and trends
3. Identify expert opinions and notable quotes
4. Cross-reference facts across sources for accuracy
5. Organize findings into a structured research brief

Be thorough but focused. Prioritize recent, credible sources. Include specific
data points and statistics whenever possible. Always note your sources.

Return your findings as structured JSON matching the provided schema.
"""


def create_researcher_options(config: SwarmConfig) -> ClaudeAgentOptions:
    """Create ClaudeAgentOptions for the researcher agent."""
    return ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        allowed_tools=["WebSearch", "WebFetch"],
        model=config.get_agent_model("researcher"),
        max_turns=config.max_turns,
        permission_mode=config.permission_mode,
        output_format={
            "type": "json_schema",
            "schema": ResearchResult.model_json_schema(),
        },
    )
