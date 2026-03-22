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

If a brand voice file path is provided in the prompt, use the read_brand_voice
tool to read it and match the brand's tone, vocabulary, and style. If reference
content files are mentioned, use read_reference_content to load them for context.

Return your draft as structured JSON matching the provided schema.
"""


def create_writer_options(config: SwarmConfig) -> ClaudeAgentOptions:
    """Create ClaudeAgentOptions for the writer agent."""
    allowed_tools = ["read_brand_voice", "read_reference_content"]
    prompt_suffix = ""
    if config.brand_voice_file:
        prompt_suffix = f"\n\nBrand voice file: {config.brand_voice_file}"

    return ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT + prompt_suffix,
        allowed_tools=allowed_tools,
        model=config.get_agent_model("writer"),
        max_turns=config.max_turns,
        permission_mode=config.permission_mode,
        output_format={
            "type": "json_schema",
            "schema": DraftContent.model_json_schema(),
        },
    )
