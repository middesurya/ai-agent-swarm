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
from agent_swarm.pipelines import TradingInsightsPipeline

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
            f"[bold]Output dir:[/] {config.output_dir}\n"
            f"[bold]Pipeline:[/] Research -> Write -> Edit -> SEO -> Social + Newsletter",
            title="Dry Run",
        ))
        return

    console.print(f"\n[bold green]Generating content for:[/] {topic}\n")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task_id = progress.add_task("Starting pipeline...", total=None)
        callback = _make_progress_callback(progress, task_id)

        pipeline = ContentPipeline(config=config, on_progress=callback)
        result = asyncio.run(pipeline.run(topic=topic, content_type=content_type))

    # Save output
    output_mgr = OutputManager(config.output_dir)
    run_dir = output_mgr.save_run(result)

    # Summary table
    table = Table(title="Pipeline Results")
    table.add_column("Stage", style="cyan")
    table.add_column("Status", style="green")
    table.add_column("Cost", justify="right")
    table.add_column("Duration", justify="right")

    for sr in result.stage_results:
        status = "[green]OK[/]" if sr.success else f"[red]FAIL: {sr.error}[/]"
        table.add_row(sr.stage_name, status, f"${sr.cost_usd:.4f}", f"{sr.duration_ms}ms")

    console.print(table)
    console.print(f"\n[bold]Total cost:[/] ${result.total_cost_usd:.4f}")
    console.print(f"[bold]Total time:[/] {result.total_duration_ms / 1000:.1f}s")
    console.print(f"[bold]Output saved to:[/] {run_dir}\n")

    if verbose and result.seo:
        console.print(Panel(result.seo.body, title=result.seo.title, subtitle=result.seo.slug))


@app.command(name="trading-insight")
def trading_insight(
    content_type: Annotated[
        str, typer.Option("--content-type", "-t", help="Content type to generate")
    ] = "all",
    max_budget: Annotated[
        Optional[float], typer.Option("--max-budget", "-b", help="Max budget in USD")
    ] = None,
    output_dir: Annotated[
        Optional[str], typer.Option("--output-dir", "-o", help="Output directory")
    ] = None,
    web_dir: Annotated[
        Optional[str],
        typer.Option("--web-dir", help="Next.js content directory for JSON artifacts"),
    ] = None,
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Print config without hitting Reddit or the API"),
    ] = False,
) -> None:
    """Scrape Reddit, pick a pain point, and run the trading-insights pipeline."""
    config = SwarmConfig()
    config.domain = "trading"

    if max_budget:
        config.max_budget_usd = max_budget
    if output_dir:
        config.output_dir = Path(output_dir)
    if web_dir:
        config.web_content_dir = Path(web_dir)

    if dry_run:
        console.print(Panel.fit(
            f"[bold]Domain:[/] {config.domain}\n"
            f"[bold]Subreddits:[/] {', '.join('r/' + s for s in config.subreddits)}\n"
            f"[bold]Time window:[/] {config.reddit_time_window}\n"
            f"[bold]Post limit/sub:[/] {config.reddit_post_limit}\n"
            f"[bold]Model:[/] {config.model} (editor: {config.editor_model})\n"
            f"[bold]Max budget:[/] ${config.max_budget_usd:.2f}\n"
            f"[bold]Output dir:[/] {config.output_dir}\n"
            f"[bold]Web content dir:[/] {config.web_content_dir}\n"
            f"[bold]Pipeline:[/] Reddit -> Pain point -> Research -> Write -> "
            f"Edit -> SEO -> Social + Newsletter",
            title="Trading Insight — Dry Run",
        ))
        return

    console.print("\n[bold green]Running weekly AI Trading Insight...[/]\n")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task_id = progress.add_task("Starting pipeline...", total=None)
        callback = _make_progress_callback(progress, task_id)

        pipeline = TradingInsightsPipeline(config=config, on_progress=callback)
        result = asyncio.run(pipeline.run(content_type=content_type))

    output_mgr = OutputManager(config.output_dir)
    run_dir = output_mgr.save_run(result)
    artifact = output_mgr.save_web_artifact(result, config.web_content_dir)

    table = Table(title="Trading Insight Pipeline Results")
    table.add_column("Stage", style="cyan")
    table.add_column("Status", style="green")
    table.add_column("Cost", justify="right")
    table.add_column("Duration", justify="right")

    for sr in result.stage_results:
        status = "[green]OK[/]" if sr.success else f"[red]FAIL: {sr.error}[/]"
        table.add_row(sr.stage_name, status, f"${sr.cost_usd:.4f}", f"{sr.duration_ms}ms")

    console.print(table)
    console.print(f"\n[bold]Pain point:[/] {result.topic}")
    console.print(f"[bold]Total cost:[/] ${result.total_cost_usd:.4f}")
    console.print(f"[bold]Total time:[/] {result.total_duration_ms / 1000:.1f}s")
    console.print(f"[bold]Run saved:[/] {run_dir}")
    console.print(f"[bold]Web artifact:[/] {artifact}\n")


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
            f"[bold]Stages:[/] {', '.join(s.stage_name for s in result.stage_results)}",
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
        console.print("[yellow]Config persistence not yet implemented.[/]")
        console.print("Set values via environment variables or .env file.")
        return

    table = Table(title="Current Configuration")
    table.add_column("Setting", style="cyan")
    table.add_column("Value")

    table.add_row("model", cfg.model)
    table.add_row("editor_model", cfg.editor_model)
    table.add_row("output_dir", str(cfg.output_dir))
    table.add_row("max_turns", str(cfg.max_turns))
    table.add_row("max_budget_usd", f"${cfg.max_budget_usd:.2f}")
    table.add_row("permission_mode", cfg.permission_mode)
    table.add_row("api_key", "***" if cfg.anthropic_api_key else "[red]NOT SET[/]")

    console.print(table)


if __name__ == "__main__":
    app()
