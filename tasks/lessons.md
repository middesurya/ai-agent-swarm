# Lessons Learned

## Architecture Decisions
- Sequential pipeline with fan-out for social+newsletter keeps costs predictable
- Pydantic models as output schemas ensure type-safe data flow between agents
- Reddit scraping uses the public JSON endpoint (no OAuth) — simpler and enough
  rate budget for a weekly schedule across four subreddits
- Long-running pipeline runs on GitHub Actions, not Vercel serverless functions;
  generated JSON is committed to the repo so a Vercel rebuild picks it up
- Domain branching lives inside each agent's `_system_prompt(config)` helper
  rather than duplicating agent files; adding a new domain means adding one
  prompt constant per agent

## Gotchas
- Next.js App Router: any component using an event handler (`onSubmit`,
  `onClick`) must declare `"use client"` or be written as a pure form with
  `action`/`method`. Otherwise `next build` times out during static
  generation.
- `pydantic-settings` parses list env vars as JSON, so `SWARM_SUBREDDITS`
  must be set as `'["algotrading","quant"]'`, not a bare comma-separated
  string.
- The Reddit public JSON endpoint requires a descriptive `User-Agent`;
  bot-looking or empty UAs get rate-limited aggressively.
- Claude Agent SDK structured output arrives on `ResultMessage.structured_output`
  as a dict but is sometimes a JSON string — always `json.loads` when it's a str
  before `Model.model_validate`.
