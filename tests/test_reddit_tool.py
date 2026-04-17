"""Tests for the Reddit scraper tool."""

from __future__ import annotations

import httpx
import pytest

from agent_swarm.tools.reddit import (
    fetch_top_posts,
    posts_as_prompt_context,
    _parse_listing,
)


SAMPLE_LISTING = {
    "data": {
        "children": [
            {
                "data": {
                    "id": "abc",
                    "subreddit": "algotrading",
                    "title": "Backtest says 300% but paper trading lost money",
                    "url": "https://example.com/x",
                    "permalink": "/r/algotrading/comments/abc/backtest/",
                    "score": 412,
                    "num_comments": 87,
                    "selftext": "My walk-forward was broken because of look-ahead bias.",
                    "created_utc": 1_730_000_000.0,
                    "stickied": False,
                }
            },
            {
                "data": {
                    "id": "sticky",
                    "subreddit": "algotrading",
                    "title": "Weekly discussion",
                    "url": "",
                    "permalink": "/r/algotrading/comments/sticky/",
                    "score": 0,
                    "num_comments": 0,
                    "selftext": "",
                    "created_utc": 0.0,
                    "stickied": True,
                }
            },
        ]
    }
}


def test_parse_listing_drops_stickied():
    posts = _parse_listing(SAMPLE_LISTING, "algotrading")
    assert len(posts) == 1
    post = posts[0]
    assert post.id == "abc"
    assert post.subreddit == "algotrading"
    assert post.score == 412
    assert post.permalink.startswith("https://www.reddit.com/r/algotrading/")


def test_posts_as_prompt_context_includes_permalink():
    posts = _parse_listing(SAMPLE_LISTING, "algotrading")
    ctx = posts_as_prompt_context(posts)
    assert "r/algotrading" in ctx
    assert "score=412" in ctx
    assert "https://www.reddit.com/r/algotrading/comments/abc/" in ctx


def test_posts_as_prompt_context_truncates_long_bodies():
    posts = _parse_listing(SAMPLE_LISTING, "algotrading")
    posts[0].selftext = "x" * 2000
    ctx = posts_as_prompt_context(posts, max_chars=100)
    assert "..." in ctx
    assert ctx.count("x") <= 100


@pytest.mark.asyncio
async def test_fetch_top_posts_mocked():
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        return httpx.Response(200, json=SAMPLE_LISTING)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(
        transport=transport, headers={"User-Agent": "test"}
    ) as client:
        posts = await fetch_top_posts(
            subreddits=["algotrading", "quant"],
            time_window="week",
            limit=5,
            client=client,
        )

    assert len(calls) == 2
    # Each subreddit produced 1 usable post (sticky dropped).
    assert len(posts) == 2
    assert all(p.title.startswith("Backtest") for p in posts)


@pytest.mark.asyncio
async def test_fetch_top_posts_tolerates_single_subreddit_error():
    def handler(request: httpx.Request) -> httpx.Response:
        if "quant" in str(request.url):
            return httpx.Response(503)
        return httpx.Response(200, json=SAMPLE_LISTING)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(
        transport=transport, headers={"User-Agent": "test"}
    ) as client:
        posts = await fetch_top_posts(
            subreddits=["algotrading", "quant"],
            client=client,
        )

    # algotrading succeeded, quant failed silently.
    assert len(posts) == 1
    assert posts[0].subreddit == "algotrading"
