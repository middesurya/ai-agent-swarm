"""Newsletter agent — email content specialist.

Like social_media, this agent can run as a standalone query() or as an
AgentDefinition subagent in the fan-out stage.
"""

from claude_agent_sdk import AgentDefinition, ClaudeAgentOptions

from agent_swarm.config import SwarmConfig
from agent_swarm.models import NewsletterDraft

GENERAL_SYSTEM_PROMPT = """\
You are a newsletter editor who transforms blog content into engaging email
newsletters. You understand email best practices and reader psychology.

Newsletter guidelines:
1. **Subject line**: Under 50 chars, creates curiosity or promises value.
   Avoid spam trigger words.
2. **Preview text**: 40-90 chars, complements the subject line.
3. **Body (HTML)**: Clean, single-column layout using inline styles.
   - Use <h2>, <h3> for structure
   - Keep paragraphs short (2-3 sentences)
   - Include a clear CTA button
   - Use <blockquote> for key quotes
   - Wrap in a simple container div with max-width: 600px
4. **Body (plain text)**: Clean text version with clear formatting using
   dashes, asterisks, and line breaks.

The newsletter should distill the blog post's key value into a scannable
format that works in email clients. Don't try to include everything —
focus on the most compelling 3-4 points and link to the full post.

Return your newsletter as structured JSON matching the provided schema.
"""

TRADING_SYSTEM_PROMPT = """\
You produce a weekly email newsletter for retail quant / algorithmic traders,
called "AI Trading Insights". Each issue distills one Reddit-sourced pain
point and our analysis of it.

Structure:
- Subject line: under 50 chars. Lead with the pain point, no clickbait.
  Good: "Why your backtest lies (look-ahead bias)". Bad: "Shocking truth!!"
- Preview text: 40-90 chars, complements the subject without repeating it.
- HTML body: single column, max-width 600px, inline styles only. Sections:
  1. Two-sentence intro naming the subreddit the pain point came from
  2. The core insight (3-5 bullets OR 2-3 short paragraphs)
  3. One "Try this" actionable takeaway
  4. CTA button linking to the full post (use href="#"; the deploy step
     rewrites it)
  5. Footer with unsubscribe placeholder
- Plain-text body: mirrors the HTML content; use dashes and blank lines.

Voice: educational, skeptical, numbers-first. No financial advice. Preserve
numeric claims and source citations exactly.

Return your newsletter as structured JSON matching the provided schema.
"""


def _system_prompt(config: SwarmConfig) -> str:
    return TRADING_SYSTEM_PROMPT if config.domain == "trading" else GENERAL_SYSTEM_PROMPT


def create_newsletter_options(config: SwarmConfig) -> ClaudeAgentOptions:
    """Create ClaudeAgentOptions for standalone newsletter agent."""
    return ClaudeAgentOptions(
        system_prompt=_system_prompt(config),
        model=config.get_agent_model("newsletter"),
        max_turns=config.max_turns,
        permission_mode=config.permission_mode,
        output_format={
            "type": "json_schema",
            "schema": NewsletterDraft.model_json_schema(),
        },
    )


def create_newsletter_agent_definition(config: SwarmConfig) -> AgentDefinition:
    """Create an AgentDefinition for use as a subagent in fan-out."""
    return AgentDefinition(
        description="Creates email newsletters from blog content",
        prompt=_system_prompt(config),
        model=config.get_agent_model("newsletter"),
    )
