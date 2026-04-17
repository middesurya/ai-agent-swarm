"""Pydantic models for data flowing between pipeline stages."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field


class RedditPost(BaseModel):
    """A single Reddit post scraped from the public listing API."""

    id: str = Field(description="Reddit post id")
    subreddit: str = Field(description="Subreddit name without the r/ prefix")
    title: str = Field(description="Post title")
    url: str = Field(description="External URL the post links to")
    permalink: str = Field(description="Permalink to the Reddit thread")
    score: int = Field(description="Net upvote score")
    num_comments: int = Field(description="Comment count")
    selftext: str = Field(default="", description="Body text for self-posts")
    created_utc: float = Field(description="Unix timestamp when the post was created")


class RedditPainPoint(BaseModel):
    """A pain point synthesized from one or more Reddit posts."""

    theme: str = Field(description="Short name for the pain point (3-7 words)")
    summary: str = Field(description="One-paragraph description of the frustration")
    severity: int = Field(ge=1, le=10, description="How painful this is for traders (1-10)")
    frequency: int = Field(ge=1, le=10, description="How often this comes up in the posts (1-10)")
    evidence_posts: list[RedditPost] = Field(
        description="Posts that support this pain point"
    )


class TradingInsightBrief(BaseModel):
    """Output of the Reddit researcher — selects the pain point to write about."""

    week_of: date = Field(description="Monday of the week covered by this brief")
    chosen_pain_point: RedditPainPoint = Field(
        description="The single pain point to write about this week"
    )
    candidate_pain_points: list[RedditPainPoint] = Field(
        default_factory=list,
        description="Other pain points that ranked lower this week",
    )
    recommended_angle: str = Field(
        description="How the writer should frame the piece (2-3 sentences)"
    )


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


class StageResult(BaseModel):
    """Result from a single pipeline stage."""

    stage_name: str
    cost_usd: float = 0.0
    duration_ms: int = 0
    success: bool = True
    error: str | None = None


class PipelineResult(BaseModel):
    """Complete result from a full pipeline run."""

    topic: str
    timestamp: datetime = Field(default_factory=datetime.now)
    reddit_brief: TradingInsightBrief | None = None
    research: ResearchResult | None = None
    draft: DraftContent | None = None
    edited: EditedContent | None = None
    seo: SEOContent | None = None
    social: SocialMediaPosts | None = None
    newsletter: NewsletterDraft | None = None
    stage_results: list[StageResult] = Field(default_factory=list)
    total_cost_usd: float = 0.0
    total_duration_ms: int = 0
    content_type: str = "all"
