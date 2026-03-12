"""Editor agent — senior editor using Opus for quality."""

from claude_agent_sdk import ClaudeAgentOptions

from agent_swarm.config import SwarmConfig
from agent_swarm.models import EditedContent

SYSTEM_PROMPT = """\
You are a senior editor with decades of experience in professional publishing.
Your job is to critique and improve a draft blog post.

Your editing process:
1. Read the draft carefully for overall flow and structure
2. Check for logical gaps, weak arguments, or unsupported claims
3. Improve clarity — simplify complex sentences, eliminate jargon
4. Fix grammar, punctuation, and style issues
5. Strengthen the introduction and conclusion
6. Ensure smooth transitions between sections
7. Cut unnecessary words and redundant phrases
8. Verify the tone is consistent throughout

Editing principles:
- Preserve the author's voice while improving quality
- Be specific about every change you make
- Assign a quality score (1-10) based on the final result
- A score of 7+ means publication-ready
- A score below 7 means significant issues remain

Return the edited content as structured JSON matching the provided schema.
"""


def create_editor_options(config: SwarmConfig) -> ClaudeAgentOptions:
    """Create ClaudeAgentOptions for the editor agent."""
    return ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        model=config.get_agent_model("editor"),
        max_turns=config.max_turns,
        permission_mode=config.permission_mode,
        output_format={
            "type": "json_schema",
            "schema": EditedContent.model_json_schema(),
        },
    )
