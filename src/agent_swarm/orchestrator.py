"""Orchestrator — runs the content generation pipeline.

Pipeline flow:
  Research → Write → Edit → SEO Optimize → [Social Media + Newsletter] (fan-out)

Each stage uses query() with structured output. The final fan-out runs
social media and newsletter agents in parallel via asyncio.gather().
"""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any, Callable

from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

from agent_swarm.agents.editor import create_editor_options
from agent_swarm.agents.newsletter import create_newsletter_options
from agent_swarm.agents.researcher import create_researcher_options
from agent_swarm.agents.seo_optimizer import create_seo_options
from agent_swarm.agents.social_media import create_social_options
from agent_swarm.agents.writer import create_writer_options
from agent_swarm.config import SwarmConfig
from agent_swarm.models import (
    DraftContent,
    EditedContent,
    NewsletterDraft,
    PipelineResult,
    ResearchResult,
    SEOContent,
    SocialMediaPosts,
    StageResult,
)

# Type alias for progress callbacks
ProgressCallback = Callable[[str, str, float], None]


class ContentPipeline:
    """Orchestrates the multi-agent content generation pipeline."""

    def __init__(
        self,
        config: SwarmConfig,
        on_progress: ProgressCallback | None = None,
    ) -> None:
        self.config = config
        self.on_progress = on_progress
        self._total_cost = 0.0
        self._stage_results: list[StageResult] = []

    def _notify(self, stage: str, status: str) -> None:
        if self.on_progress:
            self.on_progress(stage, status, self._total_cost)

    def _check_budget(self, stage_name: str) -> None:
        """Raise if cumulative cost exceeds the configured budget."""
        if self._total_cost >= self.config.max_budget_usd:
            raise RuntimeError(
                f"Budget exceeded before {stage_name}: "
                f"${self._total_cost:.4f} >= ${self.config.max_budget_usd:.2f}"
            )

    async def _run_stage(
        self,
        prompt: str,
        options: ClaudeAgentOptions,
        result_type: type,
        stage_name: str,
    ) -> Any:
        """Execute a single pipeline stage via query() and parse structured output."""
        self._check_budget(stage_name)
        self._notify(stage_name, "started")

        start = time.time()
        result_message: ResultMessage | None = None

        try:
            async for message in query(prompt=prompt, options=options):
                if isinstance(message, ResultMessage):
                    result_message = message

            if result_message is None:
                raise RuntimeError(f"No ResultMessage received from {stage_name}")

            if result_message.is_error:
                raise RuntimeError(
                    f"{stage_name} failed: {result_message.result or 'unknown error'}"
                )

            # Parse the structured output
            raw = result_message.structured_output or result_message.result
            if isinstance(raw, str):
                raw = json.loads(raw)

            parsed = result_type.model_validate(raw)

            duration_ms = int((time.time() - start) * 1000)
            cost = result_message.total_cost_usd or 0.0
            self._total_cost += cost

            self._stage_results.append(
                StageResult(
                    stage_name=stage_name,
                    cost_usd=cost,
                    duration_ms=duration_ms,
                    success=True,
                )
            )
            self._notify(stage_name, "completed")
            return parsed

        except Exception as exc:
            duration_ms = int((time.time() - start) * 1000)
            self._stage_results.append(
                StageResult(
                    stage_name=stage_name,
                    cost_usd=0,
                    duration_ms=duration_ms,
                    success=False,
                    error=str(exc),
                )
            )
            self._notify(stage_name, f"failed: {exc}")
            raise

    async def _run_fanout(
        self, seo_content: SEOContent
    ) -> tuple[SocialMediaPosts | None, NewsletterDraft | None]:
        """Run social media and newsletter agents in parallel."""
        context = (
            f"Based on the following blog post, create content.\n\n"
            f"Title: {seo_content.title}\n"
            f"Keywords: {', '.join(seo_content.keywords)}\n\n"
            f"{seo_content.body}"
        )

        social_prompt = f"Create social media posts for all platforms.\n\n{context}"
        newsletter_prompt = f"Create a newsletter email.\n\n{context}"

        social_options = create_social_options(self.config)
        newsletter_options = create_newsletter_options(self.config)

        async def run_social() -> SocialMediaPosts:
            return await self._run_stage(
                social_prompt, social_options, SocialMediaPosts, "social_media"
            )

        async def run_newsletter() -> NewsletterDraft:
            return await self._run_stage(
                newsletter_prompt, newsletter_options, NewsletterDraft, "newsletter"
            )

        results = await asyncio.gather(
            run_social(), run_newsletter(), return_exceptions=True
        )

        social = results[0] if not isinstance(results[0], Exception) else None
        newsletter = results[1] if not isinstance(results[1], Exception) else None

        # Log errors but don't fail the pipeline
        for i, r in enumerate(results):
            if isinstance(r, Exception):
                stage = "social_media" if i == 0 else "newsletter"
                self._notify(stage, f"failed: {r}")

        return social, newsletter

    async def run(
        self, topic: str, content_type: str = "all"
    ) -> PipelineResult:
        """Run the full content generation pipeline.

        Args:
            topic: The topic to generate content about.
            content_type: What to generate — "all", "blog", "social", or "newsletter".

        Returns:
            PipelineResult with all generated content and cost/timing metadata.
        """
        self._total_cost = 0.0
        self._stage_results = []
        pipeline_start = time.time()

        result = PipelineResult(topic=topic, content_type=content_type)

        # Stage 1: Research
        self._notify("pipeline", "started")
        research = await self._run_stage(
            prompt=f"Research the following topic thoroughly: {topic}",
            options=create_researcher_options(self.config),
            result_type=ResearchResult,
            stage_name="research",
        )
        result.research = research

        # Stage 2: Write
        draft = await self._run_stage(
            prompt=(
                f"Write a blog post about: {topic}\n\n"
                f"Use this research:\n{research.model_dump_json(indent=2)}"
            ),
            options=create_writer_options(self.config),
            result_type=DraftContent,
            stage_name="write",
        )
        result.draft = draft

        # Stage 3: Edit
        edited = await self._run_stage(
            prompt=(
                f"Edit and improve this blog post draft:\n\n"
                f"Title: {draft.title}\n\n{draft.body}"
            ),
            options=create_editor_options(self.config),
            result_type=EditedContent,
            stage_name="edit",
        )
        result.edited = edited

        # Stage 4: SEO Optimize
        seo = await self._run_stage(
            prompt=(
                f"Optimize this blog post for SEO:\n\n"
                f"Title: {edited.title}\n\n{edited.body}\n\n"
                f"Target topic: {topic}"
            ),
            options=create_seo_options(self.config),
            result_type=SEOContent,
            stage_name="seo",
        )
        result.seo = seo

        # Stage 5+6: Fan-out (social media + newsletter in parallel)
        if content_type in ("all", "social", "newsletter"):
            social, newsletter = await self._run_fanout(seo)
            if content_type in ("all", "social"):
                result.social = social
            if content_type in ("all", "newsletter"):
                result.newsletter = newsletter

        # Finalize
        result.total_cost_usd = self._total_cost
        result.total_duration_ms = int((time.time() - pipeline_start) * 1000)
        result.stage_results = self._stage_results

        self._notify("pipeline", "completed")
        return result
