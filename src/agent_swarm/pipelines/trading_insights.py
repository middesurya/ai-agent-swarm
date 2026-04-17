"""Trading Insights pipeline — Reddit-driven variant of ContentPipeline.

Flow:
  fetch Reddit posts -> select pain point -> Research -> Write -> Edit -> SEO
  -> fan-out (Social + Newsletter).

Reuses ``ContentPipeline._run_stage``, ``_run_fanout`` and ``_check_budget``
so cost tracking, progress callbacks and budget enforcement behave identically.
"""

from __future__ import annotations

import time
from datetime import date, timedelta

from agent_swarm.agents.reddit_researcher import create_reddit_researcher_options
from agent_swarm.agents.editor import create_editor_options
from agent_swarm.agents.researcher import create_researcher_options
from agent_swarm.agents.seo_optimizer import create_seo_options
from agent_swarm.agents.writer import create_writer_options
from agent_swarm.models import (
    DraftContent,
    EditedContent,
    PipelineResult,
    RedditPost,
    ResearchResult,
    SEOContent,
    TradingInsightBrief,
)
from agent_swarm.orchestrator import ContentPipeline
from agent_swarm.tools.reddit import fetch_top_posts, posts_as_prompt_context


def _monday_of(d: date) -> date:
    return d - timedelta(days=d.weekday())


class TradingInsightsPipeline(ContentPipeline):
    """Reddit-first pipeline for weekly algorithmic-trading insights."""

    async def _fetch_reddit(self) -> list[RedditPost]:
        """Scrape the configured subreddits. Non-agentic, no cost."""
        self._notify("reddit_fetch", "started")
        start = time.time()
        posts = await fetch_top_posts(
            subreddits=self.config.subreddits,
            time_window=self.config.reddit_time_window,
            limit=self.config.reddit_post_limit,
            user_agent=self.config.reddit_user_agent,
        )
        duration_ms = int((time.time() - start) * 1000)
        self._notify(
            "reddit_fetch",
            f"completed ({len(posts)} posts, {duration_ms}ms)",
        )
        if not posts:
            raise RuntimeError(
                "Reddit fetch returned zero posts — check user-agent or subreddit list"
            )
        return posts

    async def _select_pain_point(
        self, posts: list[RedditPost]
    ) -> TradingInsightBrief:
        prompt = (
            f"Week of {_monday_of(date.today()).isoformat()}. "
            f"Here are {len(posts)} top posts from "
            f"{', '.join('r/' + s for s in self.config.subreddits)}.\n\n"
            f"{posts_as_prompt_context(posts)}\n\n"
            "Pick the single pain point worth writing about this week."
        )
        return await self._run_stage(
            prompt=prompt,
            options=create_reddit_researcher_options(self.config),
            result_type=TradingInsightBrief,
            stage_name="reddit_research",
        )

    async def run(
        self, topic: str | None = None, content_type: str = "all"
    ) -> PipelineResult:
        """Run the full trading-insights pipeline.

        The ``topic`` argument is ignored when supplied — the topic is derived
        from the Reddit brief. It's kept in the signature for compatibility
        with ``ContentPipeline.run``.
        """
        self._total_cost = 0.0
        self._stage_results = []
        pipeline_start = time.time()

        self._notify("pipeline", "started")

        posts = await self._fetch_reddit()
        brief = await self._select_pain_point(posts)

        derived_topic = brief.chosen_pain_point.theme
        result = PipelineResult(topic=derived_topic, content_type=content_type)
        result.reddit_brief = brief

        research_prompt = (
            f"Write a research brief on the following Reddit-sourced pain point "
            f"for retail algo-traders.\n\n"
            f"Theme: {brief.chosen_pain_point.theme}\n"
            f"Summary: {brief.chosen_pain_point.summary}\n"
            f"Severity: {brief.chosen_pain_point.severity}/10, "
            f"Frequency: {brief.chosen_pain_point.frequency}/10\n\n"
            f"Recommended angle: {brief.recommended_angle}\n\n"
            f"Evidence posts:\n"
            + posts_as_prompt_context(brief.chosen_pain_point.evidence_posts)
        )
        research = await self._run_stage(
            prompt=research_prompt,
            options=create_researcher_options(self.config),
            result_type=ResearchResult,
            stage_name="research",
        )
        result.research = research

        write_prompt = (
            f"Write the blog post for this week's AI Trading Insights.\n\n"
            f"Pain point: {brief.chosen_pain_point.theme}\n"
            f"Source subreddits: "
            f"{', '.join(sorted({p.subreddit for p in brief.chosen_pain_point.evidence_posts}))}\n"
            f"Recommended angle: {brief.recommended_angle}\n\n"
            f"Research brief:\n{research.model_dump_json(indent=2)}"
        )
        draft = await self._run_stage(
            prompt=write_prompt,
            options=create_writer_options(self.config),
            result_type=DraftContent,
            stage_name="write",
        )
        result.draft = draft

        edited = await self._run_stage(
            prompt=(
                f"Edit this draft with particular attention to statistical "
                f"rigor and attribution.\n\nTitle: {draft.title}\n\n{draft.body}"
            ),
            options=create_editor_options(self.config),
            result_type=EditedContent,
            stage_name="edit",
        )
        result.edited = edited

        seo = await self._run_stage(
            prompt=(
                f"Optimize this blog post for SEO. Target audience: retail "
                f"quantitative / algorithmic traders.\n\n"
                f"Title: {edited.title}\n\n{edited.body}"
            ),
            options=create_seo_options(self.config),
            result_type=SEOContent,
            stage_name="seo",
        )
        result.seo = seo

        if content_type in ("all", "social", "newsletter"):
            social, newsletter = await self._run_fanout(seo)
            if content_type in ("all", "social"):
                result.social = social
            if content_type in ("all", "newsletter"):
                result.newsletter = newsletter

        result.total_cost_usd = self._total_cost
        result.total_duration_ms = int((time.time() - pipeline_start) * 1000)
        result.stage_results = self._stage_results

        self._notify("pipeline", "completed")
        return result
