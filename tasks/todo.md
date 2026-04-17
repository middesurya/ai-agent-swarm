# AI Agent Swarm — Task Tracker

## Active Tasks
- [ ] Verify the first live `trading-insight` run on GitHub Actions (set `ANTHROPIC_API_KEY` secret, dispatch manually)
- [ ] Import the repo on Vercel, set root directory = `web`, confirm first deploy renders the seed insight
- [ ] Point the Buttondown form at a real newsletter once one is set up
- [ ] Add error recovery for failed stages

## Completed
- [x] Pivot framework to the AI Trading Insights product
- [x] Add Reddit scraper tool (`tools/reddit.py`) and `RedditPost` / `RedditPainPoint` / `TradingInsightBrief` Pydantic models
- [x] Branch all agent system prompts on `config.domain = "trading"`
- [x] `TradingInsightsPipeline` extends `ContentPipeline` with Reddit ingest
- [x] `OutputManager.save_web_artifact()` writes `{date}.json` + `latest.json`
- [x] `agent-swarm trading-insight` CLI command
- [x] Next.js 14 site under `web/` (home / archive / insight detail / subscribe), seeded with one insight
- [x] `vercel.json` and weekly GitHub Actions workflow
- [x] Tests for Reddit tool + trading pipeline (`pytest`, 34 passing)
- [x] Update CLAUDE.md with trading domain rules
