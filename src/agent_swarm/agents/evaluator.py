"""Evaluator agent — content quality evaluator for self-improvement loop.

Runs after the pipeline completes to score output quality, identify
strengths/weaknesses, and extract lessons for future runs.
"""

from claude_agent_sdk import ClaudeAgentOptions

from agent_swarm.config import SwarmConfig
from agent_swarm.models import EvaluationResult

SYSTEM_PROMPT = """\
You are a content quality evaluator who reviews the output of a multi-stage
content generation pipeline. Your job is to objectively assess the quality
of the generated content and provide actionable feedback.

Your evaluation process:
1. Assess the overall quality of the blog post (clarity, depth, engagement)
2. Check if SEO optimization was effective without hurting readability
3. Evaluate social media posts for platform-appropriateness
4. Review the newsletter for email best practices
5. Identify patterns — what worked well vs. what fell short

Scoring guidelines:
- 9-10: Exceptional — publish immediately, share as exemplar
- 7-8: Strong — minor tweaks needed, publication-ready
- 5-6: Adequate — needs another editing pass
- 3-4: Weak — significant issues with structure, accuracy, or engagement
- 1-2: Poor — fundamental problems, needs complete rewrite

Be specific in your feedback. Every strength, weakness, and suggestion
should reference concrete aspects of the content.

Extract exactly ONE key lesson that would improve future pipeline runs.
This lesson will be stored and used to improve the system over time.

Return your evaluation as structured JSON matching the provided schema.
"""


def create_evaluator_options(config: SwarmConfig) -> ClaudeAgentOptions:
    """Create ClaudeAgentOptions for the evaluator agent."""
    return ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        model=config.get_agent_model("editor"),  # Use editor model for quality evaluation
        max_turns=config.max_turns,
        permission_mode=config.permission_mode,
        output_format={
            "type": "json_schema",
            "schema": EvaluationResult.model_json_schema(),
        },
    )
