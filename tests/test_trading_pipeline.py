"""Tests for the TradingInsightsPipeline (no API calls)."""

from __future__ import annotations

from datetime import date

import pytest

from agent_swarm.config import SwarmConfig
from agent_swarm.models import (
    DraftContent,
    EditedContent,
    PipelineResult,
    RedditPainPoint,
    RedditPost,
    ResearchResult,
    SEOContent,
    TradingInsightBrief,
)
from agent_swarm.pipelines import TradingInsightsPipeline


def _post(i: int) -> RedditPost:
    return RedditPost(
        id=f"id{i}",
        subreddit="algotrading",
        title=f"Post {i}",
        url="https://example.com",
        permalink=f"https://www.reddit.com/r/algotrading/comments/id{i}/",
        score=100 + i,
        num_comments=10 + i,
        selftext=f"body {i}",
        created_utc=1.0,
    )


def test_pipeline_init():
    config = SwarmConfig()
    pipeline = TradingInsightsPipeline(config=config)
    assert pipeline._total_cost == 0.0
    assert pipeline.config.domain == "trading"


def test_trading_insight_brief_model():
    pp = RedditPainPoint(
        theme="Look-ahead bias",
        summary="Traders keep using future data in their backtests.",
        severity=9,
        frequency=8,
        evidence_posts=[_post(1), _post(2)],
    )
    brief = TradingInsightBrief(
        week_of=date(2026, 4, 13),
        chosen_pain_point=pp,
        candidate_pain_points=[],
        recommended_angle="Teach walk-forward with a Python example.",
    )
    roundtrip = TradingInsightBrief.model_validate_json(brief.model_dump_json())
    assert roundtrip == brief


def test_pipeline_result_accepts_reddit_brief():
    result = PipelineResult(topic="Look-ahead bias")
    assert result.reddit_brief is None
    result.reddit_brief = TradingInsightBrief(
        week_of=date(2026, 4, 13),
        chosen_pain_point=RedditPainPoint(
            theme="Test",
            summary="Summary",
            severity=5,
            frequency=5,
            evidence_posts=[_post(1)],
        ),
        candidate_pain_points=[],
        recommended_angle="Angle.",
    )
    dumped = result.model_dump_json()
    reloaded = PipelineResult.model_validate_json(dumped)
    assert reloaded.reddit_brief is not None
    assert reloaded.reddit_brief.chosen_pain_point.theme == "Test"


@pytest.mark.asyncio
async def test_pipeline_run_end_to_end_mocked(monkeypatch, tmp_path):
    """Exercise run() with every agent stage stubbed out."""
    config = SwarmConfig(max_budget_usd=100.0)
    config.output_dir = tmp_path
    config.web_content_dir = tmp_path / "web"

    pipeline = TradingInsightsPipeline(config=config)

    posts = [_post(i) for i in range(3)]

    async def fake_fetch(self):
        return posts

    pain_point = RedditPainPoint(
        theme="Overfitting",
        summary="ML strategies overfit via temporal leakage.",
        severity=9,
        frequency=8,
        evidence_posts=posts[:2],
    )
    brief = TradingInsightBrief(
        week_of=date(2026, 4, 13),
        chosen_pain_point=pain_point,
        candidate_pain_points=[],
        recommended_angle="Explain walk-forward validation.",
    )

    stage_outputs: dict[str, object] = {
        "reddit_research": brief,
        "research": ResearchResult(
            topic="Overfitting",
            key_findings=["Walk-forward matters"],
            sources=["https://arxiv.org/abs/1234"],
            raw_notes="notes",
        ),
        "write": DraftContent(
            title="Why your ML backtest lies",
            body="## body\n\ncontent",
            word_count=1200,
            target_audience="retail quants",
        ),
        "edit": EditedContent(
            title="Why your ML backtest lies",
            body="## body\n\nedited",
            changes_made=["tightened intro"],
            quality_score=8,
        ),
        "seo": SEOContent(
            title="Why your ML backtest lies",
            meta_description="A meta description that is long enough.",
            body="## body\n\nseo",
            keywords=["overfitting", "walk-forward"],
            slug="ml-backtest-lies",
        ),
    }

    async def fake_run_stage(prompt, options, result_type, stage_name):
        pipeline._total_cost += 0.01
        return stage_outputs[stage_name]

    async def fake_fanout(seo_content):
        return None, None

    monkeypatch.setattr(
        TradingInsightsPipeline, "_fetch_reddit", fake_fetch, raising=True
    )
    monkeypatch.setattr(pipeline, "_run_stage", fake_run_stage, raising=True)
    monkeypatch.setattr(pipeline, "_run_fanout", fake_fanout, raising=True)

    result = await pipeline.run(content_type="all")

    assert result.topic == "Overfitting"
    assert result.reddit_brief is not None
    assert result.seo is not None
    assert result.seo.slug == "ml-backtest-lies"
    assert result.total_cost_usd > 0
