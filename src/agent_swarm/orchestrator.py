"""Orchestrator — runs the content generation pipeline.

Pipeline flow:
  Research → Write → Edit → SEO Optimize → [Social Media + Newsletter] (fan-out)

Each stage uses query() with structured output. The final fan-out runs
social media and newsletter agents in parallel via asyncio.gather().
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from pathlib import Path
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
    EvaluationResult,
    NewsletterDraft,
    PipelineResult,
    ResearchResult,
    SEOContent,
    SocialMediaPosts,
    StageResult,
)

logger = logging.getLogger(__name__)

# Type alias for progress callbacks
ProgressCallback = Callable[[str, str, float], None]

# Type alias for streaming token callbacks
StreamCallback = Callable[[str, str], None]


class ContentPipeline:
    """Orchestrates the multi-agent content generation pipeline."""

    def __init__(
        self,
        config: SwarmConfig,
        on_progress: ProgressCallback | None = None,
        on_stream: StreamCallback | None = None,
    ) -> None:
        self.config = config
        self.on_progress = on_progress
        self.on_stream = on_stream
        self._total_cost = 0.0
        self._stage_results: list[StageResult] = []

    def _notify(self, stage: str, status: str) -> None:
        if self.on_progress:
            self.on_progress(stage, status, self._total_cost)

    def _stream(self, stage: str, text: str) -> None:
        if self.on_stream:
            self.on_stream(stage, text)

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
        """Execute a single pipeline stage via query() with retry logic."""
        self._check_budget(stage_name)
        self._notify(stage_name, "started")

        max_attempts = 1 + self.config.max_retries
        last_exc: Exception | None = None
        retries_used = 0

        for attempt in range(max_attempts):
            if attempt > 0:
                delay = self.config.retry_delay_base ** attempt
                self._notify(stage_name, f"retrying ({attempt}/{self.config.max_retries}) after {delay:.0f}s")
                await asyncio.sleep(delay)
                retries_used = attempt

            start = time.time()
            result_message: ResultMessage | None = None

            try:
                async for message in query(prompt=prompt, options=options):
                    if isinstance(message, ResultMessage):
                        result_message = message
                    elif self.on_stream and hasattr(message, "text"):
                        self._stream(stage_name, message.text)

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
                        retries=retries_used,
                    )
                )
                self._notify(stage_name, "completed")
                return parsed

            except RuntimeError as exc:
                if "Budget exceeded" in str(exc):
                    raise
                last_exc = exc
                logger.warning("Stage %s attempt %d failed: %s", stage_name, attempt + 1, exc)
                continue

            except Exception as exc:
                last_exc = exc
                logger.warning("Stage %s attempt %d failed: %s", stage_name, attempt + 1, exc)
                continue

        # All retries exhausted
        duration_ms = int((time.time() - start) * 1000)
        self._stage_results.append(
            StageResult(
                stage_name=stage_name,
                cost_usd=0,
                duration_ms=duration_ms,
                success=False,
                error=str(last_exc),
                retries=retries_used,
            )
        )
        self._notify(stage_name, f"failed: {last_exc}")
        raise last_exc  # type: ignore[misc]

    async def _run_fanout(
        self, seo_content: SEOContent, content_type: str = "all"
    ) -> tuple[SocialMediaPosts | None, NewsletterDraft | None]:
        """Run social media and newsletter agents in parallel."""
        context = (
            f"Based on the following blog post, create content.\n\n"
            f"Title: {seo_content.title}\n"
            f"Keywords: {', '.join(seo_content.keywords)}\n\n"
            f"{seo_content.body}"
        )

        tasks: list[asyncio.Task] = []
        task_names: list[str] = []

        if content_type in ("all", "social"):
            social_prompt = f"Create social media posts for all platforms.\n\n{context}"
            social_options = create_social_options(self.config)

            async def run_social() -> SocialMediaPosts:
                return await self._run_stage(
                    social_prompt, social_options, SocialMediaPosts, "social_media"
                )

            tasks.append(asyncio.ensure_future(run_social()))
            task_names.append("social")

        if content_type in ("all", "newsletter"):
            newsletter_prompt = f"Create a newsletter email.\n\n{context}"
            newsletter_options = create_newsletter_options(self.config)

            async def run_newsletter() -> NewsletterDraft:
                return await self._run_stage(
                    newsletter_prompt, newsletter_options, NewsletterDraft, "newsletter"
                )

            tasks.append(asyncio.ensure_future(run_newsletter()))
            task_names.append("newsletter")

        if not tasks:
            return None, None

        results = await asyncio.gather(*tasks, return_exceptions=True)

        social: SocialMediaPosts | None = None
        newsletter: NewsletterDraft | None = None

        for name, result in zip(task_names, results):
            if isinstance(result, Exception):
                self._notify(name, f"failed: {result}")
            elif name == "social":
                social = result
            elif name == "newsletter":
                newsletter = result

        return social, newsletter

    def _find_cached_run(self, topic: str) -> PipelineResult | None:
        """Find the most recent cached run for the given topic."""
        from slugify import slugify

        from agent_swarm.output import OutputManager

        output_mgr = OutputManager(self.config.output_dir)
        topic_slug = slugify(topic, max_length=50)

        for run_dir in sorted(Path(self.config.output_dir).iterdir(), reverse=True):
            if not run_dir.is_dir():
                continue
            if topic_slug in run_dir.name:
                loaded = output_mgr.load_run(run_dir.name)
                if loaded:
                    return loaded
        return None

    async def _run_evaluation(self, result: PipelineResult) -> EvaluationResult | None:
        """Run the evaluator agent on the pipeline output."""
        if not self.config.enable_evaluation:
            return None

        from agent_swarm.agents.evaluator import create_evaluator_options

        context_parts = [f"Topic: {result.topic}"]
        if result.seo:
            context_parts.append(f"Title: {result.seo.title}")
            context_parts.append(f"Body:\n{result.seo.body}")
        if result.edited:
            context_parts.append(f"Editor quality score: {result.edited.quality_score}/10")
            context_parts.append(f"Changes made: {', '.join(result.edited.changes_made)}")
        if result.social:
            context_parts.append(f"Twitter posts: {len(result.social.twitter)}")
        if result.newsletter:
            context_parts.append(f"Newsletter subject: {result.newsletter.subject_line}")

        prompt = (
            "Evaluate the quality of this content pipeline output. "
            "Score it, identify strengths and weaknesses, provide suggestions, "
            "and extract one key lesson learned.\n\n"
            + "\n".join(context_parts)
        )

        try:
            evaluation = await self._run_stage(
                prompt=prompt,
                options=create_evaluator_options(self.config),
                result_type=EvaluationResult,
                stage_name="evaluation",
            )

            # Append lesson to tasks/lessons.md
            lessons_path = Path("tasks/lessons.md")
            if lessons_path.exists():
                current = lessons_path.read_text(encoding="utf-8")
                lessons_path.write_text(
                    current.rstrip()
                    + f"\n- {evaluation.lesson_learned} (score: {evaluation.overall_score}/10, topic: {result.topic})\n",
                    encoding="utf-8",
                )

            return evaluation
        except Exception as exc:
            logger.warning("Evaluation failed: %s", exc)
            return None

    async def run(
        self,
        topic: str,
        content_type: str = "all",
        from_stage: str | None = None,
    ) -> PipelineResult:
        """Run the full content generation pipeline.

        Args:
            topic: The topic to generate content about.
            content_type: What to generate — "all", "blog", "social", or "newsletter".
            from_stage: Resume from this stage, loading prior stages from cache.

        Returns:
            PipelineResult with all generated content and cost/timing metadata.
        """
        self._total_cost = 0.0
        self._stage_results = []
        pipeline_start = time.time()

        result = PipelineResult(topic=topic, content_type=content_type)

        # Stage ordering for cache lookups
        stage_order = ["research", "write", "edit", "seo", "social_media", "newsletter"]

        # Load cached results if --from-stage is specified
        cached: PipelineResult | None = None
        if from_stage and from_stage in stage_order:
            cached = self._find_cached_run(topic)
            if not cached:
                logger.warning("No cached run found for topic '%s', running full pipeline", topic)
                from_stage = None

        self._notify("pipeline", "started")

        # Stage 1: Research
        if from_stage and cached and stage_order.index(from_stage) > stage_order.index("research"):
            result.research = cached.research
            result.from_cache.append("research")
            self._notify("research", "loaded from cache")
        else:
            research = await self._run_stage(
                prompt=f"Research the following topic thoroughly: {topic}",
                options=create_researcher_options(self.config),
                result_type=ResearchResult,
                stage_name="research",
            )
            result.research = research
            if from_stage == "research":
                from_stage = None  # Start fresh from here

        research = result.research

        # Stage 2: Write
        if from_stage and cached and stage_order.index(from_stage) > stage_order.index("write"):
            result.draft = cached.draft
            result.from_cache.append("write")
            self._notify("write", "loaded from cache")
        else:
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

        draft = result.draft

        # Stage 3: Edit
        if from_stage and cached and stage_order.index(from_stage) > stage_order.index("edit"):
            result.edited = cached.edited
            result.from_cache.append("edit")
            self._notify("edit", "loaded from cache")
        else:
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

        edited = result.edited

        # Stage 4: SEO Optimize
        if from_stage and cached and stage_order.index(from_stage) > stage_order.index("seo"):
            result.seo = cached.seo
            result.from_cache.append("seo")
            self._notify("seo", "loaded from cache")
        else:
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

        seo = result.seo

        # Stage 5+6: Fan-out (social media + newsletter in parallel)
        # Content-type routing: only run fan-out stages that are requested
        if content_type in ("all", "social", "newsletter"):
            social, newsletter = await self._run_fanout(seo, content_type)
            if content_type in ("all", "social"):
                result.social = social
            if content_type in ("all", "newsletter"):
                result.newsletter = newsletter

        # Stage 7: Evaluation (optional)
        evaluation = await self._run_evaluation(result)
        if evaluation:
            result.evaluation = evaluation

        # Finalize
        result.total_cost_usd = self._total_cost
        result.total_duration_ms = int((time.time() - pipeline_start) * 1000)
        result.stage_results = self._stage_results

        self._notify("pipeline", "completed")
        return result
