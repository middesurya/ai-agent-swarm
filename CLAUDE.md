# AI Agent Swarm — Project Instructions

## Overview
Multi-agent content generation framework where specialized Claude agents collaborate:
Research → Write → Edit → SEO Optimize → Social Media + Newsletter

## Architecture
- **API:** Claude Agent SDK (`claude-agent-sdk`)
- **Orchestration:** Sequential `query()` for pipeline stages, subagent fan-out for social+newsletter
- **UI:** Typer CLI + Streamlit dashboard
- **Storage:** Local JSON/MD files in `output/{date}_{slug}/`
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
