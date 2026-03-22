"""Output manager for saving and loading pipeline results."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from slugify import slugify

from agent_swarm.models import PipelineResult

logger = logging.getLogger(__name__)


class OutputManager:
    """Manages saving, listing, and loading pipeline run outputs."""

    def __init__(self, output_dir: Path) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _run_dir(self, result: PipelineResult) -> Path:
        date_str = result.timestamp.strftime("%Y-%m-%d")
        slug = slugify(result.topic, max_length=50)
        return self.output_dir / f"{date_str}_{slug}"

    def save_run(self, result: PipelineResult, formats: list[str] | None = None) -> Path:
        """Save a complete pipeline result to disk.

        Args:
            result: The pipeline result to save.
            formats: Optional export formats (e.g., ["pdf", "wordpress"]).
        """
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
                + "\n\n## Sources\n"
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

        if result.evaluation:
            (run_dir / "evaluation.json").write_text(
                result.evaluation.model_dump_json(indent=2), encoding="utf-8"
            )

        # Export additional formats
        if formats:
            if "pdf" in formats:
                self.export_pdf(result, run_dir / "blog-post.pdf")
            if "wordpress" in formats:
                self.export_wordpress_html(result, run_dir / "blog-post-wordpress.html")

        return run_dir

    def export_pdf(self, result: PipelineResult, output_path: Path) -> Path:
        """Export the blog post as a PDF file.

        Requires weasyprint and markdown packages (install with pip install ai-agent-swarm[export]).
        """
        if not result.seo:
            logger.warning("No SEO content to export as PDF")
            return output_path

        try:
            import markdown
            from weasyprint import HTML
        except ImportError:
            logger.warning(
                "PDF export requires 'weasyprint' and 'markdown'. "
                "Install with: pip install weasyprint markdown"
            )
            # Write a placeholder message
            output_path.write_text(
                "PDF export requires weasyprint and markdown packages.\n"
                "Install: pip install weasyprint markdown\n",
                encoding="utf-8",
            )
            return output_path

        html_body = markdown.markdown(
            result.seo.body,
            extensions=["extra", "codehilite", "toc"],
        )

        full_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{result.seo.title}</title>
    <style>
        body {{ font-family: Georgia, serif; max-width: 800px; margin: 40px auto; padding: 0 20px; line-height: 1.6; color: #333; }}
        h1 {{ color: #1a1a1a; border-bottom: 2px solid #eee; padding-bottom: 10px; }}
        h2 {{ color: #2a2a2a; margin-top: 2em; }}
        h3 {{ color: #3a3a3a; }}
        blockquote {{ border-left: 4px solid #ddd; margin: 1em 0; padding: 0.5em 1em; color: #666; }}
        code {{ background: #f4f4f4; padding: 2px 6px; border-radius: 3px; }}
        .meta {{ color: #888; font-size: 0.9em; margin-bottom: 2em; }}
    </style>
</head>
<body>
    <h1>{result.seo.title}</h1>
    <p class="meta">{result.seo.meta_description}</p>
    {html_body}
</body>
</html>"""

        HTML(string=full_html).write_pdf(str(output_path))
        return output_path

    def export_wordpress_html(self, result: PipelineResult, output_path: Path) -> Path:
        """Export as WordPress-ready HTML with proper classes and structure."""
        if not result.seo:
            logger.warning("No SEO content to export as WordPress HTML")
            return output_path

        try:
            import markdown
        except ImportError:
            logger.warning("WordPress export requires 'markdown'. Install: pip install markdown")
            output_path.write_text(
                "WordPress export requires markdown package.\nInstall: pip install markdown\n",
                encoding="utf-8",
            )
            return output_path

        html_body = markdown.markdown(
            result.seo.body,
            extensions=["extra", "codehilite", "toc"],
        )

        # WordPress-ready HTML with wp-block classes
        keywords_meta = ", ".join(result.seo.keywords)
        wordpress_html = f"""<!-- wp:post-title -->
<h1 class="wp-block-post-title">{result.seo.title}</h1>
<!-- /wp:post-title -->

<!-- wp:post-meta -->
<meta name="description" content="{result.seo.meta_description}">
<meta name="keywords" content="{keywords_meta}">
<!-- /wp:post-meta -->

<!-- wp:post-content -->
<div class="wp-block-post-content entry-content">
{html_body}
</div>
<!-- /wp:post-content -->

<!-- SEO Data -->
<!-- slug: {result.seo.slug} -->
<!-- keywords: {keywords_meta} -->
"""

        output_path.write_text(wordpress_html, encoding="utf-8")
        return output_path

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
