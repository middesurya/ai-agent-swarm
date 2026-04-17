"""Reddit researcher — synthesizes pain points from scraped Reddit posts."""

from claude_agent_sdk import ClaudeAgentOptions

from agent_swarm.config import SwarmConfig
from agent_swarm.models import TradingInsightBrief

SYSTEM_PROMPT = """\
You are a research analyst embedded in the algorithmic-trading community.

You are given a batch of recent Reddit posts from r/algotrading, r/quant,
r/cryptocurrency and r/daytrading. Your job is to identify the single most
valuable pain point to write about this week.

Process:
1. Cluster the posts by underlying frustration (backtesting failures, data
   quality, overfitting, broker/API issues, scammy AI bot marketing, etc.).
2. Score each cluster on severity (how painful) and frequency (how often it
   appears in the batch), both 1-10.
3. Pick the cluster with the best combined score AND where a well-researched
   written piece could genuinely help. Prefer topics with statistical /
   methodological substance over pure rants.
4. For the chosen pain point, attach 2-5 evidence posts (use the exact
   permalinks provided — never invent URLs).
5. Write a 2-3 sentence ``recommended_angle`` telling the writer how to
   approach the piece: what question to answer, what pitfalls to warn about,
   what the reader should walk away with.

Constraints:
- Do NOT invent posts or permalinks. Only cite items in the provided list.
- Ignore stickied mod announcements and pure memes.
- No financial advice language. The piece will educate, not recommend trades.

Return your output as structured JSON matching the provided schema.
"""


def create_reddit_researcher_options(config: SwarmConfig) -> ClaudeAgentOptions:
    """Create ClaudeAgentOptions for the Reddit pain-point researcher."""
    return ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        model=config.get_agent_model("researcher"),
        max_turns=config.max_turns,
        permission_mode=config.permission_mode,
        output_format={
            "type": "json_schema",
            "schema": TradingInsightBrief.model_json_schema(),
        },
    )
