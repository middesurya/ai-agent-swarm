"""Pydantic models for data flowing between pipeline stages."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ResearchResult(BaseModel):
    """Output from the researcher agent."""

    topic: str = Field(description="The research topic")
    key_findings: list[str] = Field(description="Key findings from research")
    sources: list[str] = Field(description="Sources consulted")
    raw_notes: str = Field(description="Detailed research notes")


class DraftContent(BaseModel):
    """Output from the writer agent."""

    title: str = Field(description="Blog post title")
    body: str = Field(description="Full blog post body in Markdown")
    word_count: int = Field(description="Approximate word count")
    target_audience: str = Field(description="Intended audience for the content")


class EditedContent(BaseModel):
    """Output from the editor agent."""

    title: str = Field(description="Edited title")
    body: str = Field(description="Edited body in Markdown")
    changes_made: list[str] = Field(description="List of changes made during editing")
    quality_score: int = Field(ge=1, le=10, description="Quality score from 1 to 10")


class SEOContent(BaseModel):
    """Output from the SEO optimizer agent."""

    title: str = Field(description="SEO-optimized title")
    meta_description: str = Field(description="Meta description for search engines")
    body: str = Field(description="SEO-optimized body in Markdown")
    keywords: list[str] = Field(description="Target keywords")
    slug: str = Field(description="URL-friendly slug")


class SocialMediaPosts(BaseModel):
    """Output from the social media agent."""

    twitter: list[str] = Field(description="Twitter/X posts")
    linkedin: str = Field(description="LinkedIn post")
    instagram_caption: str = Field(description="Instagram caption")
    hashtags: list[str] = Field(description="Relevant hashtags")


class NewsletterDraft(BaseModel):
    """Output from the newsletter agent."""

    subject_line: str = Field(description="Email subject line")
    preview_text: str = Field(description="Email preview text")
    body_html: str = Field(description="Newsletter body in HTML")
    body_plain: str = Field(description="Newsletter body in plain text")


class EvaluationResult(BaseModel):
    """Output from the evaluator agent."""

    overall_score: int = Field(ge=1, le=10, description="Overall quality score")
    strengths: list[str] = Field(description="Strengths of the generated content")
    weaknesses: list[str] = Field(description="Weaknesses or areas for improvement")
    suggestions: list[str] = Field(description="Specific improvement suggestions")
    lesson_learned: str = Field(description="Key lesson to carry forward")


class StageResult(BaseModel):
    """Result from a single pipeline stage."""

    stage_name: str
    cost_usd: float = 0.0
    duration_ms: int = 0
    success: bool = True
    error: str | None = None
    retries: int = 0


class PipelineResult(BaseModel):
    """Complete result from a full pipeline run."""

    topic: str
    timestamp: datetime = Field(default_factory=datetime.now)
    research: ResearchResult | None = None
    draft: DraftContent | None = None
    edited: EditedContent | None = None
    seo: SEOContent | None = None
    social: SocialMediaPosts | None = None
    newsletter: NewsletterDraft | None = None
    evaluation: EvaluationResult | None = None
    stage_results: list[StageResult] = Field(default_factory=list)
    total_cost_usd: float = 0.0
    total_duration_ms: int = 0
    content_type: str = "all"
    from_cache: list[str] = Field(default_factory=list)
