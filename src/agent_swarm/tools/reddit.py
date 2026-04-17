"""Reddit scraper — hits the public JSON listing API (no OAuth required).

The public endpoint at ``https://www.reddit.com/r/{sub}/top.json`` returns the
same listing data that the website renders. We stay well under the 60 req/min
unauthenticated limit (4 subreddits × once/week).
"""

from __future__ import annotations

import asyncio
from typing import Any

import httpx

from agent_swarm.models import RedditPost

REDDIT_BASE = "https://www.reddit.com"


def _parse_listing(payload: dict[str, Any], subreddit: str) -> list[RedditPost]:
    children = payload.get("data", {}).get("children", [])
    posts: list[RedditPost] = []
    for child in children:
        data = child.get("data") or {}
        if data.get("stickied"):
            continue
        posts.append(
            RedditPost(
                id=data.get("id", ""),
                subreddit=data.get("subreddit", subreddit),
                title=data.get("title", ""),
                url=data.get("url", ""),
                permalink=f"{REDDIT_BASE}{data.get('permalink', '')}",
                score=int(data.get("score", 0)),
                num_comments=int(data.get("num_comments", 0)),
                selftext=data.get("selftext", "") or "",
                created_utc=float(data.get("created_utc", 0.0)),
            )
        )
    return posts


async def fetch_top_posts(
    subreddits: list[str],
    time_window: str = "week",
    limit: int = 25,
    user_agent: str = "ai-trading-insights/0.1",
    client: httpx.AsyncClient | None = None,
) -> list[RedditPost]:
    """Fetch top posts from each subreddit for the given time window.

    Posts are returned flat (not grouped by subreddit) so downstream prompts can
    compare across communities. Subreddits are queried concurrently.
    """

    close_client = client is None
    if client is None:
        client = httpx.AsyncClient(
            headers={"User-Agent": user_agent},
            timeout=httpx.Timeout(20.0),
            follow_redirects=True,
        )

    async def fetch_one(sub: str) -> list[RedditPost]:
        url = f"{REDDIT_BASE}/r/{sub}/top.json"
        resp = await client.get(
            url, params={"t": time_window, "limit": limit}
        )
        resp.raise_for_status()
        return _parse_listing(resp.json(), sub)

    try:
        results = await asyncio.gather(
            *(fetch_one(s) for s in subreddits), return_exceptions=True
        )
    finally:
        if close_client:
            await client.aclose()

    posts: list[RedditPost] = []
    for sub, result in zip(subreddits, results):
        if isinstance(result, Exception):
            continue
        posts.extend(result)
    return posts


def posts_as_prompt_context(posts: list[RedditPost], max_chars: int = 800) -> str:
    """Render posts into a compact prompt block for the Reddit researcher."""
    lines: list[str] = []
    for p in posts:
        body = (p.selftext or "").strip().replace("\n", " ")
        if len(body) > max_chars:
            body = body[: max_chars - 3] + "..."
        lines.append(
            f"- r/{p.subreddit} | score={p.score} | comments={p.num_comments}\n"
            f"  title: {p.title}\n"
            f"  permalink: {p.permalink}\n"
            f"  body: {body}"
        )
    return "\n".join(lines)
