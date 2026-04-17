# AI Agent Swarm — Project Instructions

## Overview
Multi-agent content generation framework where specialized Claude agents collaborate:
Research → Write → Edit → SEO Optimize → Social Media + Newsletter

Flagship product: **AI Trading Insights** — a weekly Reddit-driven pipeline
that mines r/algotrading, r/quant, r/cryptocurrency, r/daytrading for the
hottest pain point of the week, then publishes a rigorous, educational
breakdown to the Next.js site on Vercel.

## Architecture
- **API:** Claude Agent SDK (`claude-agent-sdk`)
- **Orchestration:** Sequential `query()` for pipeline stages, subagent fan-out for social+newsletter
- **Base pipeline:** `ContentPipeline` (`orchestrator.py`) — topic-driven
- **Trading pipeline:** `TradingInsightsPipeline` (`pipelines/trading_insights.py`) — Reddit-driven, extends the base
- **Reddit access:** public JSON API (`tools/reddit.py`), no OAuth
- **UI:** Typer CLI + Next.js site under `web/` deployed to Vercel (Streamlit is dev-only)
- **Storage:** Local JSON/MD files in `output/{date}_{slug}/`; public JSON committed to `web/content/insights/`
- **Automation:** GitHub Actions weekly cron runs the pipeline, commits JSON, Vercel auto-rebuilds
- **Models:** Sonnet default, Opus for editor (configurable per agent via env vars)

## Workflow Rules

### Plan Node Default
Always start with a plan before executing. Think through the approach, identify edge cases.

### Subagent Strategy
Use `AgentDefinition` for social media and newsletter agents. They run as subagents via the `agents` dict on `ClaudeAgentOptions`.

### Self-Improvement Loop
After each pipeline run, review output quality. Track patterns in `tasks/lessons.md`.

### Verification Before Done
Never mark something complete without running it. Test the output, verify the structure.

### Demand Elegance
Code should be clean, well-structured, and use Pydantic models for all data contracts. No raw dicts flowing between stages.

### Autonomous Bug Fixing
If a stage fails, attempt recovery before surfacing to the user. Log the error, try once more.

## Domain: Algorithmic / Quant Trading Insights

When `config.domain == "trading"` the agents use trading-specific system prompts.
The rules below apply to ALL trading-domain content.

- **No financial advice.** Never tell the reader to buy, sell, long, short,
  hold, or allocate. Explain mechanics and statistics, not trades.
- **Attribute every Reddit reference.** Always name the source subreddit
  (e.g. "as a r/algotrading thread noted") and include the exact permalink
  when the post is quoted. Never invent URLs, quotes, or usernames.
- **Cite numeric claims.** Every Sharpe, drawdown, return, or p-value needs a
  source URL in `research.sources`. Unverifiable claims must be flagged or cut.
- **Call out common pitfalls** where relevant: survivorship bias, look-ahead
  bias, overfitting, temporal-leakage in cross-validation, transaction-cost
  and slippage omission.
- **No hype.** Strip "crush the market", "insane returns", "secret strategy",
  "AI-powered alpha". Retail quants bounce on that language.
- **Target reader:** retail quantitative / algorithmic traders, Python-fluent,
  stats-literate, skeptical. Write for them.

## Task Management
1. Plan first — outline steps before coding
2. Verify — test each change
3. Track — update `tasks/todo.md`
4. Explain — document non-obvious decisions
5. Capture lessons — add to `tasks/lessons.md`

## Core Principles
- **Simplicity:** Minimal abstractions, direct code paths
- **No laziness:** Complete implementations, no TODOs left behind
- **Minimal impact:** Changes should be surgical, not sweeping

## Code Patterns
- All inter-agent data uses Pydantic models from `models.py`
- Agent options use `output_format={"type": "json_schema", "schema": Model.model_json_schema()}`
- Cost tracking accumulates from `ResultMessage.total_cost_usd`
- Progress callbacks fire at each stage transition
- Domain switching lives in each agent's `_system_prompt(config)` helper — extend there rather than duplicating agents
- Reddit payloads are parsed into `RedditPost` Pydantic models before ever touching an agent prompt
