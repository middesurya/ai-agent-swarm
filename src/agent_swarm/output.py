"""Output manager for saving and loading pipeline results."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from slugify import slugify

from agent_swarm.models import PipelineResult


class OutputManager:
    """Manages saving, listing, and loading pipeline run outputs."""

    def __init__(self, output_dir: Path) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _run_dir(self, result: PipelineResult) -> Path:
        date_str = result.timestamp.strftime("%Y-%m-%d")
        slug = slugify(result.topic, max_length=50)
        return self.output_dir / f"{date_str}_{slug}"

    def save_run(self, result: PipelineResult) -> Path:
        """Save a complete pipeline result to disk."""
        run_dir = self._run_dir(result)
        run_dir.mkdir(parents=True, exist_ok=True)

        # metadata.json — full structured result
        (run_dir / "metadata.json").write_text(
            result.model_dump_json(indent=2), encoding="utf-8"
        )

        # Individual stage files
        if result.research:
            (run_dir / "research.md").write_text(
                f"# Research: {result.topic}\n\n"
                f"## Key Findings\n"
                + "\n".join(f"- {f}" for f in result.research.key_findings)
                + f"\n\n## Sources\n"
                + "\n".join(f"- {s}" for s in result.research.sources)
                + f"\n\n## Notes\n{result.research.raw_notes}\n",
                encoding="utf-8",
            )

        if result.draft:
            (run_dir / "draft.md").write_text(
                f"# {result.draft.title}\n\n{result.draft.body}\n",
                encoding="utf-8",
            )

        if result.edited:
            (run_dir / "edited.md").write_text(
                f"# {result.edited.title}\n\n{result.edited.body}\n"
                f"\n---\n## Editor Notes\n"
                f"Quality Score: {result.edited.quality_score}/10\n\n"
                f"### Changes Made\n"
                + "\n".join(f"- {c}" for c in result.edited.changes_made)
                + "\n",
                encoding="utf-8",
            )

        if result.seo:
            (run_dir / "blog-post.md").write_text(
                f"---\n"
                f"title: \"{result.seo.title}\"\n"
                f"description: \"{result.seo.meta_description}\"\n"
                f"slug: {result.seo.slug}\n"
                f"keywords: {result.seo.keywords}\n"
                f"---\n\n"
                f"{result.seo.body}\n",
                encoding="utf-8",
            )

        if result.social:
            (run_dir / "social-media.json").write_text(
                result.social.model_dump_json(indent=2), encoding="utf-8"
            )

        if result.newsletter:
            (run_dir / "newsletter.html").write_text(
                result.newsletter.body_html, encoding="utf-8"
            )
            (run_dir / "newsletter.txt").write_text(
                f"Subject: {result.newsletter.subject_line}\n"
                f"Preview: {result.newsletter.preview_text}\n\n"
                f"{result.newsletter.body_plain}\n",
                encoding="utf-8",
            )

        return run_dir

    def save_web_artifact(
        self, result: PipelineResult, web_content_dir: Path
    ) -> Path:
        """Write the insight JSON consumed by the Next.js frontend.

        Produces ``{date}.json`` (keyed by run timestamp) and overwrites
        ``latest.json``. The payload is the full ``PipelineResult`` — the
        frontend decides which fields to render.
        """
        web_content_dir = Path(web_content_dir)
        web_content_dir.mkdir(parents=True, exist_ok=True)

        date_str = result.timestamp.strftime("%Y-%m-%d")
        slug = slugify(result.topic, max_length=50) or "insight"
        filename = f"{date_str}-{slug}.json"

        payload = result.model_dump_json(indent=2)
        artifact_path = web_content_dir / filename
        artifact_path.write_text(payload, encoding="utf-8")
        (web_content_dir / "latest.json").write_text(payload, encoding="utf-8")
        return artifact_path

    def list_runs(self, limit: int = 20) -> list[dict]:
        """List past runs sorted by date (newest first)."""
        runs = []
        if not self.output_dir.exists():
            return runs

        for run_dir in sorted(self.output_dir.iterdir(), reverse=True):
            if not run_dir.is_dir() or run_dir.name == ".gitkeep":
                continue

            meta_file = run_dir / "metadata.json"
            if meta_file.exists():
                meta = json.loads(meta_file.read_text(encoding="utf-8"))
                runs.append(
                    {
                        "run_id": run_dir.name,
                        "topic": meta.get("topic", ""),
                        "timestamp": meta.get("timestamp", ""),
                        "total_cost_usd": meta.get("total_cost_usd", 0),
                        "content_type": meta.get("content_type", "all"),
                        "path": str(run_dir),
                    }
                )

            if len(runs) >= limit:
                break

        return runs

    def load_run(self, run_id: str) -> PipelineResult | None:
        """Load a PipelineResult from disk by run_id (directory name)."""
        run_dir = self.output_dir / run_id
        meta_file = run_dir / "metadata.json"

        if not meta_file.exists():
            return None

        data = json.loads(meta_file.read_text(encoding="utf-8"))
        return PipelineResult.model_validate(data)
