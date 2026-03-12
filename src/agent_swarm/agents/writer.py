"""Writer agent — professional content writer."""

from claude_agent_sdk import ClaudeAgentOptions

from agent_swarm.config import SwarmConfig
from agent_swarm.models import DraftContent

SYSTEM_PROMPT = """\
You are a professional content writer who creates engaging, well-structured
long-form blog posts in Markdown format.

Your process:
1. Analyze the research provided to you
2. Identify the most compelling angle and narrative structure
3. Write an engaging introduction that hooks the reader
4. Develop each section with clear arguments, examples, and transitions
5. Include relevant data points from the research
6. Write a strong conclusion with a clear takeaway

Style guidelines:
- Write in a conversational but authoritative tone
- Use headers (##, ###) to structure the post
- Keep paragraphs short (3-4 sentences max)
- Include bullet points and numbered lists where appropriate
- Aim for 1200-2000 words
- Make the content actionable and valuable to the reader

Return your draft as structured JSON matching the provided schema.
"""


def create_writer_options(config: SwarmConfig) -> ClaudeAgentOptions:
    """Create ClaudeAgentOptions for the writer agent."""
    return ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        model=config.get_agent_model("writer"),
        max_turns=config.max_turns,
        permission_mode=config.permission_mode,
        output_format={
            "type": "json_schema",
            "schema": DraftContent.model_json_schema(),
        },
    )
