"""Typer CLI for AI Agent Swarm."""

from __future__ import annotations

import asyncio
import subprocess
import sys
from pathlib import Path
from typing import Annotated, Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from agent_swarm.config import SwarmConfig
from agent_swarm.orchestrator import ContentPipeline
from agent_swarm.output import OutputManager

app = typer.Typer(
    name="agent-swarm",
    help="Multi-agent content generation powered by Claude.",
    no_args_is_help=True,
)
console = Console()


def _make_progress_callback(progress: Progress, task_id):
    """Create a progress callback that updates the rich progress bar."""

    def callback(stage: str, status: str, cost: float) -> None:
        progress.update(
            task_id,
            description=f"[cyan]{stage}[/] — {status}  [dim](${cost:.4f})[/]",
        )

    return callback


def _make_stream_callback(console_obj: Console, verbose: bool):
    """Create a streaming callback that prints tokens in real-time."""

    def callback(stage: str, text: str) -> None:
        if verbose:
            console_obj.print(text, end="", highlight=False)

    return callback


@app.command()
def generate(
    topic: Annotated[str, typer.Argument(help="Topic to generate content about")],
    content_type: Annotated[
        str, typer.Option("--content-type", "-t", help="Content type to generate")
    ] = "all",
    model: Annotated[
        Optional[str], typer.Option("--model", "-m", help="Override default model")
    ] = None,
    max_budget: Annotated[
        Optional[float], typer.Option("--max-budget", "-b", help="Max budget in USD")
    ] = None,
    output_dir: Annotated[
        Optional[str], typer.Option("--output-dir", "-o", help="Output directory")
    ] = None,
    verbose: Annotated[
        bool, typer.Option("--verbose", "-v", help="Verbose output")
    ] = False,
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Show what would run without calling API")
    ] = False,
    from_stage: Annotated[
        Optional[str],
        typer.Option(
            "--from-stage",
            "-f",
            help="Resume from stage (write, edit, seo, social_media, newsletter)",
        ),
    ] = None,
    output_format: Annotated[
        Optional[str],
        typer.Option("--format", help="Export formats: md,pdf,wordpress (comma-separated)"),
    ] = None,
) -> None:
    """Generate content about a topic using the agent pipeline."""
    config = SwarmConfig()

    if model:
        config.model = model
    if max_budget:
        config.max_budget_usd = max_budget
    if output_dir:
        config.output_dir = Path(output_dir)

    if dry_run:
        console.print(Panel.fit(
            f"[bold]Topic:[/] {topic}\n"
            f"[bold]Content type:[/] {content_type}\n"
            f"[bold]Model:[/] {config.model}\n"
            f"[bold]Editor model:[/] {config.editor_model}\n"
            f"[bold]Max budget:[/] ${config.max_budget_usd:.2f}\n"
            f"[bold]Max retries:[/] {config.max_retries}\n"
            f"[bold]Output dir:[/] {config.output_dir}\n"
            f"[bold]From stage:[/] {from_stage or 'beginning'}\n"
            f"[bold]Export formats:[/] {output_format or 'md'}\n"
            f"[bold]Pipeline:[/] Research -> Write -> Edit -> SEO -> Social + Newsletter",
            title="Dry Run",
        ))
        return

    console.print(f"\n[bold green]Generating content for:[/] {topic}\n")

    # Parse export formats
    formats = []
    if output_format:
        formats = [f.strip() for f in output_format.split(",")]

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task_id = progress.add_task("Starting pipeline...", total=None)
        callback = _make_progress_callback(progress, task_id)
        stream_cb = _make_stream_callback(console, verbose)

        pipeline = ContentPipeline(
            config=config, on_progress=callback, on_stream=stream_cb
        )
        result = asyncio.run(
            pipeline.run(topic=topic, content_type=content_type, from_stage=from_stage)
        )

    # Save output
    output_mgr = OutputManager(config.output_dir)
    run_dir = output_mgr.save_run(result, formats=formats)

    # Summary table
    table = Table(title="Pipeline Results")
    table.add_column("Stage", style="cyan")
    table.add_column("Status", style="green")
    table.add_column("Cost", justify="right")
    table.add_column("Duration", justify="right")
    table.add_column("Retries", justify="right")

    for sr in result.stage_results:
        status = "[green]OK[/]" if sr.success else f"[red]FAIL: {sr.error}[/]"
        table.add_row(
            sr.stage_name, status, f"${sr.cost_usd:.4f}", f"{sr.duration_ms}ms", str(sr.retries)
        )

    console.print(table)
    console.print(f"\n[bold]Total cost:[/] ${result.total_cost_usd:.4f}")
    console.print(f"[bold]Total time:[/] {result.total_duration_ms / 1000:.1f}s")
    console.print(f"[bold]Output saved to:[/] {run_dir}")

    if result.from_cache:
        console.print(f"[bold]Cached stages:[/] {', '.join(result.from_cache)}")

    if result.evaluation:
        console.print(
            f"\n[bold]Evaluation:[/] {result.evaluation.overall_score}/10"
            f" — {result.evaluation.lesson_learned}"
        )

    if verbose and result.seo:
        console.print(Panel(result.seo.body, title=result.seo.title, subtitle=result.seo.slug))

    console.print()


@app.command(name="list")
def list_runs(
    limit: Annotated[int, typer.Option("--limit", "-n", help="Max runs to show")] = 10,
    output_dir: Annotated[
        Optional[str], typer.Option("--output-dir", "-o", help="Output directory")
    ] = None,
) -> None:
    """List past pipeline runs."""
    config = SwarmConfig()
    if output_dir:
        config.output_dir = Path(output_dir)

    output_mgr = OutputManager(config.output_dir)
    runs = output_mgr.list_runs(limit=limit)

    if not runs:
        console.print("[dim]No runs found.[/]")
        return

    table = Table(title="Past Runs")
    table.add_column("Run ID", style="cyan")
    table.add_column("Topic")
    table.add_column("Type")
    table.add_column("Cost", justify="right")
    table.add_column("Date")

    for run in runs:
        table.add_row(
            run["run_id"],
            run["topic"][:50],
            run["content_type"],
            f"${run['total_cost_usd']:.4f}",
            run["timestamp"][:19],
        )

    console.print(table)


@app.command()
def show(
    run_id: Annotated[str, typer.Argument(help="Run ID (directory name)")],
    stage: Annotated[
        Optional[str],
        typer.Option("--stage", "-s", help="Show specific stage output"),
    ] = None,
    output_dir: Annotated[
        Optional[str], typer.Option("--output-dir", "-o", help="Output directory")
    ] = None,
) -> None:
    """Show details of a past pipeline run."""
    config = SwarmConfig()
    if output_dir:
        config.output_dir = Path(output_dir)

    output_mgr = OutputManager(config.output_dir)
    result = output_mgr.load_run(run_id)

    if not result:
        console.print(f"[red]Run not found:[/] {run_id}")
        raise typer.Exit(1)

    stage_map = {
        "research": result.research,
        "draft": result.draft,
        "edited": result.edited,
        "seo": result.seo,
        "social": result.social,
        "newsletter": result.newsletter,
        "evaluation": result.evaluation,
    }

    if stage:
        data = stage_map.get(stage)
        if data is None:
            console.print(f"[red]Stage not found or empty:[/] {stage}")
            raise typer.Exit(1)
        console.print_json(data.model_dump_json(indent=2))
    else:
        console.print(Panel.fit(
            f"[bold]Topic:[/] {result.topic}\n"
            f"[bold]Type:[/] {result.content_type}\n"
            f"[bold]Cost:[/] ${result.total_cost_usd:.4f}\n"
            f"[bold]Duration:[/] {result.total_duration_ms / 1000:.1f}s\n"
            f"[bold]Stages:[/] {', '.join(s.stage_name for s in result.stage_results)}"
            + (f"\n[bold]Cached:[/] {', '.join(result.from_cache)}" if result.from_cache else "")
            + (f"\n[bold]Eval:[/] {result.evaluation.overall_score}/10" if result.evaluation else ""),
            title=f"Run: {run_id}",
        ))

        for name, data in stage_map.items():
            if data is not None:
                console.print(f"\n[bold cyan]{name.upper()}[/] — available (use --stage {name} to view)")


@app.command()
def dashboard(
    port: Annotated[int, typer.Option("--port", "-p", help="Streamlit port")] = 8501,
) -> None:
    """Launch the Streamlit dashboard."""
    dashboard_path = Path(__file__).parent.parent / "dashboard" / "app.py"

    if not dashboard_path.exists():
        console.print("[red]Dashboard app not found.[/]")
        raise typer.Exit(1)

    console.print(f"[green]Launching dashboard on port {port}...[/]")
    subprocess.run(
        [sys.executable, "-m", "streamlit", "run", str(dashboard_path), "--server.port", str(port)],
        check=False,
    )


# Map of user-facing config keys to env var names
_CONFIG_ENV_MAP = {
    "model": "SWARM_MODEL",
    "editor_model": "SWARM_EDITOR_MODEL",
    "output_dir": "SWARM_OUTPUT_DIR",
    "max_turns": "SWARM_MAX_TURNS",
    "max_budget_usd": "SWARM_MAX_BUDGET_USD",
    "max_retries": "SWARM_MAX_RETRIES",
    "retry_delay_base": "SWARM_RETRY_DELAY_BASE",
    "enable_evaluation": "SWARM_ENABLE_EVALUATION",
    "brand_voice_file": "SWARM_BRAND_VOICE_FILE",
    "permission_mode": "SWARM_PERMISSION_MODE",
    "researcher_model": "SWARM_RESEARCHER_MODEL",
    "writer_model": "SWARM_WRITER_MODEL",
    "seo_model": "SWARM_SEO_MODEL",
    "social_model": "SWARM_SOCIAL_MODEL",
    "newsletter_model": "SWARM_NEWSLETTER_MODEL",
}


@app.command()
def config(
    show_all: Annotated[bool, typer.Option("--show", help="Show current config")] = False,
    set_value: Annotated[
        Optional[str], typer.Option("--set", help="Set a config value (KEY=VALUE)")
    ] = None,
) -> None:
    """View or modify configuration."""
    cfg = SwarmConfig()

    if set_value:
        if "=" not in set_value:
            console.print("[red]Format: KEY=VALUE (e.g., model=haiku)[/]")
            raise typer.Exit(1)

        key, value = set_value.split("=", 1)
        key = key.strip()
        value = value.strip()

        env_key = _CONFIG_ENV_MAP.get(key)
        if not env_key:
            console.print(f"[red]Unknown config key:[/] {key}")
            console.print(f"[dim]Available keys: {', '.join(_CONFIG_ENV_MAP.keys())}[/]")
            raise typer.Exit(1)

        SwarmConfig.save_to_env(env_key, value)
        console.print(f"[green]Saved:[/] {key} = {value} (in .env as {env_key}={value})")
        return

    table = Table(title="Current Configuration")
    table.add_column("Setting", style="cyan")
    table.add_column("Value")

    table.add_row("model", cfg.model)
    table.add_row("editor_model", cfg.editor_model)
    table.add_row("output_dir", str(cfg.output_dir))
    table.add_row("max_turns", str(cfg.max_turns))
    table.add_row("max_budget_usd", f"${cfg.max_budget_usd:.2f}")
    table.add_row("max_retries", str(cfg.max_retries))
    table.add_row("retry_delay_base", f"{cfg.retry_delay_base:.1f}s")
    table.add_row("enable_evaluation", str(cfg.enable_evaluation))
    table.add_row("brand_voice_file", str(cfg.brand_voice_file) if cfg.brand_voice_file else "[dim]not set[/]")
    table.add_row("permission_mode", cfg.permission_mode)
    table.add_row("api_key", "***" if cfg.anthropic_api_key else "[red]NOT SET[/]")

    console.print(table)


if __name__ == "__main__":
    app()
