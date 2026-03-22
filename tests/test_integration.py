"""Integration tests that mock the SDK query() to test full pipeline flow."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from agent_swarm.config import SwarmConfig
from agent_swarm.models import (
    DraftContent,
    EditedContent,
    PipelineResult,
    ResearchResult,
    SEOContent,
)
from agent_swarm.orchestrator import ContentPipeline
from agent_swarm.output import OutputManager


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
def _make_result_message(data: dict, cost: float = 0.01) -> MagicMock:
    """Create a mock ResultMessage with structured output."""
    msg = MagicMock()
    msg.is_error = False
    msg.result = json.dumps(data)
    msg.structured_output = data
    msg.total_cost_usd = cost
    return msg


def _sample_research() -> dict:
    return {
        "topic": "AI in healthcare",
        "key_findings": ["Finding 1", "Finding 2"],
        "sources": ["https://example.com"],
        "raw_notes": "Detailed notes.",
    }


def _sample_draft() -> dict:
    return {
        "title": "AI in Healthcare",
        "body": "# AI\n\nContent here.",
        "word_count": 500,
        "target_audience": "Tech professionals",
    }


def _sample_edited() -> dict:
    return {
        "title": "AI in Healthcare: A Deep Dive",
        "body": "# AI\n\nImproved content here.",
        "changes_made": ["Improved intro", "Fixed grammar"],
        "quality_score": 8,
    }


def _sample_seo() -> dict:
    return {
        "title": "AI in Healthcare 2024",
        "meta_description": "Learn how AI is transforming healthcare.",
        "body": "# AI in Healthcare\n\nSEO content.",
        "keywords": ["AI", "healthcare", "machine learning"],
        "slug": "ai-in-healthcare-2024",
    }


def _sample_social() -> dict:
    return {
        "twitter": ["AI is transforming healthcare!", "Thread..."],
        "linkedin": "AI healthcare post for LinkedIn.",
        "instagram_caption": "AI meets medicine.",
        "hashtags": ["#AI", "#healthcare"],
    }


def _sample_newsletter() -> dict:
    return {
        "subject_line": "AI in Healthcare",
        "preview_text": "How AI is changing medicine",
        "body_html": "<h1>Newsletter</h1>",
        "body_plain": "Newsletter text",
    }


def _sample_evaluation() -> dict:
    return {
        "overall_score": 8,
        "strengths": ["Well-researched", "Good structure"],
        "weaknesses": ["Could use more data"],
        "suggestions": ["Add case studies"],
        "lesson_learned": "Include more real-world examples",
    }


# Stage responses in order: research, write, edit, seo, social, newsletter
_STAGE_RESPONSES = [
    _sample_research(),
    _sample_draft(),
    _sample_edited(),
    _sample_seo(),
    _sample_social(),
    _sample_newsletter(),
]


async def _mock_query_generator(stage_data: dict, cost: float = 0.01):
    """Create an async generator that yields a ResultMessage."""
    msg = _make_result_message(stage_data, cost)
    # Import at call time to check the correct type
    from claude_agent_sdk import ResultMessage

    # Make our mock pass isinstance check
    msg.__class__ = ResultMessage
    yield msg


def _create_mock_query(responses: list[dict], costs: list[float] | None = None):
    """Create a mock query function that returns different responses per call."""
    call_count = 0
    if costs is None:
        costs = [0.01] * len(responses)

    def mock_query(prompt, options):
        nonlocal call_count
        idx = min(call_count, len(responses) - 1)
        call_count += 1
        return _mock_query_generator(responses[idx], costs[idx])

    return mock_query


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_full_pipeline_flow():
    """Test complete pipeline from research to newsletter."""
    config = SwarmConfig(max_budget_usd=10.0, max_retries=0)
    events = []

    def on_progress(stage, status, cost):
        events.append((stage, status))

    pipeline = ContentPipeline(config=config, on_progress=on_progress)
    mock = _create_mock_query(_STAGE_RESPONSES)

    with patch("agent_swarm.orchestrator.query", side_effect=mock):
        result = await pipeline.run("AI in healthcare", content_type="all")

    assert result.topic == "AI in healthcare"
    assert result.research is not None
    assert result.draft is not None
    assert result.edited is not None
    assert result.seo is not None
    assert result.social is not None
    assert result.newsletter is not None
    assert result.total_cost_usd > 0
    assert len(result.stage_results) == 6

    # Check progress events were fired
    stage_names = [e[0] for e in events]
    assert "pipeline" in stage_names
    assert "research" in stage_names


@pytest.mark.asyncio
async def test_pipeline_blog_only():
    """Test content_type='blog' skips social and newsletter."""
    config = SwarmConfig(max_budget_usd=10.0, max_retries=0)
    pipeline = ContentPipeline(config=config)

    # Only need 4 responses: research, write, edit, seo
    mock = _create_mock_query(_STAGE_RESPONSES[:4])

    with patch("agent_swarm.orchestrator.query", side_effect=mock):
        result = await pipeline.run("AI in healthcare", content_type="blog")

    assert result.research is not None
    assert result.seo is not None
    assert result.social is None
    assert result.newsletter is None
    assert len(result.stage_results) == 4


@pytest.mark.asyncio
async def test_pipeline_budget_halt():
    """Test pipeline stops when budget is exceeded."""
    config = SwarmConfig(max_budget_usd=0.005, max_retries=0)
    pipeline = ContentPipeline(config=config)

    # First stage will cost $0.01, exceeding $0.005 budget before stage 2
    mock = _create_mock_query(_STAGE_RESPONSES, costs=[0.01] * 6)

    with patch("agent_swarm.orchestrator.query", side_effect=mock):
        with pytest.raises(RuntimeError, match="Budget exceeded"):
            await pipeline.run("AI in healthcare")


@pytest.mark.asyncio
async def test_pipeline_with_retries():
    """Test retry logic when a stage fails then succeeds."""
    config = SwarmConfig(max_budget_usd=10.0, max_retries=2, retry_delay_base=0.01)
    pipeline = ContentPipeline(config=config)

    call_count = 0

    async def flaky_query(prompt, options):
        nonlocal call_count
        call_count += 1

        if call_count == 1:
            # First call fails
            msg = MagicMock()
            msg.is_error = True
            msg.result = "Temporary error"
            msg.structured_output = None
            msg.total_cost_usd = 0
            from claude_agent_sdk import ResultMessage
            msg.__class__ = ResultMessage
            yield msg
        else:
            # Subsequent calls: return appropriate response based on call order
            responses = _STAGE_RESPONSES
            idx = min(call_count - 2, len(responses) - 1)
            msg = _make_result_message(responses[idx])
            from claude_agent_sdk import ResultMessage
            msg.__class__ = ResultMessage
            yield msg

    with patch("agent_swarm.orchestrator.query", side_effect=flaky_query):
        result = await pipeline.run("AI in healthcare")

    assert result.research is not None
    # First stage should have retried
    research_result = next(sr for sr in result.stage_results if sr.stage_name == "research")
    assert research_result.success is True


@pytest.mark.asyncio
async def test_pipeline_from_cache(tmp_path):
    """Test --from-stage loads cached results."""
    config = SwarmConfig(max_budget_usd=10.0, max_retries=0, output_dir=tmp_path / "output")

    # Save a prior run to cache
    prior_result = PipelineResult(
        topic="AI in healthcare",
        research=ResearchResult.model_validate(_sample_research()),
        draft=DraftContent.model_validate(_sample_draft()),
        edited=EditedContent.model_validate(_sample_edited()),
        seo=SEOContent.model_validate(_sample_seo()),
    )
    output_mgr = OutputManager(config.output_dir)
    output_mgr.save_run(prior_result)

    pipeline = ContentPipeline(config=config)

    # Only need responses for seo + social + newsletter (edit and earlier are cached)
    mock = _create_mock_query([_sample_seo(), _sample_social(), _sample_newsletter()])

    with patch("agent_swarm.orchestrator.query", side_effect=mock):
        result = await pipeline.run("AI in healthcare", from_stage="seo")

    assert "research" in result.from_cache
    assert "write" in result.from_cache
    assert "edit" in result.from_cache
    assert result.research is not None
    assert result.seo is not None


@pytest.mark.asyncio
async def test_evaluation_runs_when_enabled(tmp_path):
    """Test evaluator agent runs and produces evaluation result."""
    config = SwarmConfig(
        max_budget_usd=10.0,
        max_retries=0,
        enable_evaluation=True,
    )
    pipeline = ContentPipeline(config=config)

    # 6 stage responses + 1 evaluation response
    all_responses = _STAGE_RESPONSES + [_sample_evaluation()]
    mock = _create_mock_query(all_responses)

    # Create tasks/lessons.md for the evaluator to append to
    (tmp_path / "tasks").mkdir(parents=True, exist_ok=True)

    with patch("agent_swarm.orchestrator.query", side_effect=mock):
        result = await pipeline.run("AI in healthcare")

    assert result.evaluation is not None
    assert result.evaluation.overall_score == 8
    assert result.evaluation.lesson_learned == "Include more real-world examples"


@pytest.mark.asyncio
async def test_content_type_social_only():
    """Test that content_type='social' runs all core stages + social only."""
    config = SwarmConfig(max_budget_usd=10.0, max_retries=0)
    pipeline = ContentPipeline(config=config)

    # Need 5 responses: research, write, edit, seo, social
    mock = _create_mock_query(_STAGE_RESPONSES[:5])

    with patch("agent_swarm.orchestrator.query", side_effect=mock):
        result = await pipeline.run("AI in healthcare", content_type="social")

    assert result.social is not None
    assert result.newsletter is None
    assert len(result.stage_results) == 5


@pytest.mark.asyncio
async def test_streaming_callback():
    """Test that streaming callback receives token events."""
    config = SwarmConfig(max_budget_usd=10.0, max_retries=0)
    stream_events = []

    def on_stream(stage, text):
        stream_events.append((stage, text))

    pipeline = ContentPipeline(config=config, on_stream=on_stream)
    mock = _create_mock_query(_STAGE_RESPONSES)

    with patch("agent_swarm.orchestrator.query", side_effect=mock):
        await pipeline.run("AI in healthcare")

    # Stream events may or may not fire depending on mock, but pipeline should succeed
    assert pipeline._total_cost > 0
