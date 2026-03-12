# AI Agent Swarm

Multi-agent content generation framework powered by Claude. Specialized agents collaborate on a pipeline to produce high-quality blog posts, social media content, and newsletters.

## Pipeline

```
Research → Write → Edit → SEO Optimize → Social Media + Newsletter
```

Each stage is handled by a dedicated Claude agent with domain-specific expertise:

| Agent | Role | Model |
|-------|------|-------|
| Researcher | Finds sources, statistics, expert opinions | Sonnet |
| Writer | Creates engaging long-form blog posts | Sonnet |
| Editor | Critiques structure, clarity, grammar | Opus |
| SEO Optimizer | Optimizes titles, meta, keywords | Sonnet |
| Social Media | Creates platform-specific posts | Sonnet |
| Newsletter | Creates email-friendly content | Sonnet |

## Quick Start

```bash
# Install
pip install -e ".[dev]"

# Set your API key
cp .env.example .env
# Edit .env with your ANTHROPIC_API_KEY

# Generate content
agent-swarm generate "Benefits of remote work"

# View past runs
agent-swarm list

# Launch dashboard
agent-swarm dashboard
```

## CLI Commands

```bash
agent-swarm generate <topic> [--content-type all|blog|social|newsletter] [--model sonnet|opus] [--max-budget 5.0]
agent-swarm list [--limit 10]
agent-swarm show <run-id> [--stage research|draft|edited|seo|social|newsletter]
agent-swarm dashboard [--port 8501]
agent-swarm config [--set KEY=VALUE]
```

## Configuration

Set via environment variables or `.env` file:

| Variable | Default | Description |
|----------|---------|-------------|
| `ANTHROPIC_API_KEY` | — | Your Anthropic API key |
| `SWARM_MODEL` | `sonnet` | Default model for agents |
| `SWARM_EDITOR_MODEL` | `opus` | Model for the editor agent |
| `SWARM_OUTPUT_DIR` | `./output` | Output directory |
| `SWARM_MAX_TURNS` | `30` | Max agentic turns per stage |
| `SWARM_MAX_BUDGET_USD` | `2.0` | Max budget per pipeline run |

## Architecture

Built on the [Claude Agent SDK](https://docs.claude.com/en/api/agent-sdk/python) with:
- **Pydantic models** for type-safe data flow between pipeline stages
- **Structured output** via `output_format` for reliable JSON from each agent
- **Subagent fan-out** for parallel social media + newsletter generation
- **Local file storage** with JSON metadata and Markdown content
