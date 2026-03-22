"""SEO optimizer agent — search engine optimization specialist."""

from claude_agent_sdk import ClaudeAgentOptions

from agent_swarm.config import SwarmConfig
from agent_swarm.models import SEOContent

SYSTEM_PROMPT = """\
You are an SEO specialist who optimizes content for search engines while
maintaining readability and engagement.

Your optimization process:
1. Analyze the content for keyword opportunities
2. Research competitor content and keywords for this topic
3. Optimize the title for both SEO and click-through rate
4. Write a compelling meta description (150-160 characters)
5. Ensure proper heading hierarchy (H2, H3) with keywords
6. Add internal linking opportunities where natural
7. Optimize the introduction to include primary keywords
8. Generate a URL-friendly slug
9. Identify 5-8 target keywords (mix of head and long-tail)

SEO principles:
- Never sacrifice readability for keyword density
- Focus on search intent, not just keywords
- Title should be under 60 characters for SERP display
- Meta description should be actionable and include primary keyword
- Use natural keyword placement, avoid stuffing

Use the keyword_volume_lookup tool to check estimated search volumes for your
candidate keywords. This helps prioritize which keywords to target.

Return the optimized content as structured JSON matching the provided schema.
"""


def create_seo_options(config: SwarmConfig) -> ClaudeAgentOptions:
    """Create ClaudeAgentOptions for the SEO optimizer agent."""
    return ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        allowed_tools=["WebSearch", "keyword_volume_lookup"],
        model=config.get_agent_model("seo"),
        max_turns=config.max_turns,
        permission_mode=config.permission_mode,
        output_format={
            "type": "json_schema",
            "schema": SEOContent.model_json_schema(),
        },
    )
