"""Tests for Pydantic models."""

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


def test_research_result_roundtrip():
    data = {
        "topic": "Remote work",
        "key_findings": ["Finding 1", "Finding 2"],
        "sources": ["https://example.com"],
        "raw_notes": "Detailed notes here.",
    }
    result = ResearchResult.model_validate(data)
    assert result.topic == "Remote work"
    assert len(result.key_findings) == 2
    parsed = ResearchResult.model_validate_json(result.model_dump_json())
    assert parsed == result


def test_draft_content():
    draft = DraftContent(
        title="Test Post",
        body="# Hello\n\nContent here.",
        word_count=100,
        target_audience="Developers",
    )
    assert draft.word_count == 100
    schema = DraftContent.model_json_schema()
    assert "title" in schema["properties"]


def test_edited_content_quality_score_bounds():
    valid = EditedContent(
        title="T", body="B", changes_made=["Fix grammar"], quality_score=7
    )
    assert valid.quality_score == 7

    import pytest

    with pytest.raises(Exception):
        EditedContent(title="T", body="B", changes_made=[], quality_score=0)
    with pytest.raises(Exception):
        EditedContent(title="T", body="B", changes_made=[], quality_score=11)


def test_seo_content():
    seo = SEOContent(
        title="SEO Title",
        meta_description="A description",
        body="Content",
        keywords=["remote", "work"],
        slug="seo-title",
    )
    assert seo.slug == "seo-title"


def test_social_media_posts():
    posts = SocialMediaPosts(
        twitter=["Tweet 1", "Tweet 2"],
        linkedin="LinkedIn post",
        instagram_caption="Insta caption",
        hashtags=["#remote", "#work"],
    )
    assert len(posts.twitter) == 2


def test_newsletter_draft():
    nl = NewsletterDraft(
        subject_line="Subject",
        preview_text="Preview",
        body_html="<h1>Hello</h1>",
        body_plain="Hello",
    )
    assert nl.subject_line == "Subject"


def test_pipeline_result_defaults():
    result = PipelineResult(topic="Test")
    assert result.total_cost_usd == 0.0
    assert result.research is None
    assert result.stage_results == []


def test_stage_result():
    sr = StageResult(stage_name="research", cost_usd=0.01, duration_ms=500)
    assert sr.success is True
    assert sr.error is None


def test_all_models_produce_json_schema():
    """Verify all models can generate JSON schemas for output_format."""
    models = [
        ResearchResult,
        DraftContent,
        EditedContent,
        SEOContent,
        SocialMediaPosts,
        NewsletterDraft,
    ]
    for model_cls in models:
        schema = model_cls.model_json_schema()
        assert "properties" in schema
        assert schema.get("type") == "object"
