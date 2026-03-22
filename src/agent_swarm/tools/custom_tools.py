"""Custom MCP tools for agent swarm pipeline.

These tools are available to agents during pipeline execution:
- read_brand_voice: Reads a brand voice/style guide file
- read_reference_content: Reads reference content for context
- keyword_volume_lookup: Simulated keyword research (mock data, structured for future API)
"""

from __future__ import annotations

import json
from pathlib import Path


def read_brand_voice(file_path: str) -> str:
    """Read a brand voice or style guide file.

    Args:
        file_path: Path to the brand voice/style guide file.

    Returns:
        The contents of the brand voice file, or an error message.
    """
    path = Path(file_path)
    if not path.exists():
        return f"Brand voice file not found: {file_path}"
    if not path.is_file():
        return f"Path is not a file: {file_path}"
    return path.read_text(encoding="utf-8")


def read_reference_content(file_path: str) -> str:
    """Read a reference content file for additional context.

    Args:
        file_path: Path to the reference content file.

    Returns:
        The contents of the reference file, or an error message.
    """
    path = Path(file_path)
    if not path.exists():
        return f"Reference file not found: {file_path}"
    if not path.is_file():
        return f"Path is not a file: {file_path}"
    content = path.read_text(encoding="utf-8")
    # Truncate very large files to avoid overwhelming context
    max_chars = 50_000
    if len(content) > max_chars:
        content = content[:max_chars] + "\n\n[...truncated...]"
    return content


def keyword_volume_lookup(keywords: list[str]) -> str:
    """Look up estimated search volumes for keywords.

    This is currently a mock implementation that returns structured data.
    In production, this would connect to a keyword research API (e.g.,
    SEMrush, Ahrefs, or Google Keyword Planner).

    Args:
        keywords: List of keywords to look up.

    Returns:
        JSON string with keyword volume data.
    """
    # Mock data — structured for future API integration
    results = {}
    for kw in keywords:
        word_count = len(kw.split())
        # Simulate: shorter keywords = higher volume, longer = more specific
        if word_count <= 1:
            volume = 10000
            difficulty = "high"
            cpc = 2.50
        elif word_count <= 3:
            volume = 2500
            difficulty = "medium"
            cpc = 1.75
        else:
            volume = 500
            difficulty = "low"
            cpc = 0.80

        results[kw] = {
            "monthly_volume": volume,
            "difficulty": difficulty,
            "cpc_usd": cpc,
            "trend": "stable",
        }

    return json.dumps(
        {
            "keywords": results,
            "note": "Mock data — connect to a keyword API for real volumes",
        },
        indent=2,
    )
