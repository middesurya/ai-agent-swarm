# AI Agent Swarm — Task Tracker

## Active Tasks
- [ ] Test full pipeline end-to-end with real API keys
- [ ] Install weasyprint for PDF export support

## Completed
- [x] Complete initial implementation
- [x] Add error recovery with configurable retries and exponential backoff
- [x] Implement custom MCP tools (brand voice, reference content, keyword volume)
- [x] Add evaluator agent for self-improvement feedback loop
- [x] Implement persistent config (CLI --set and dashboard save to .env)
- [x] Add stage-level caching with --from-stage resume
- [x] Fix content-type routing (blog/social/newsletter skip unnecessary stages)
- [x] Add streaming progress callbacks for CLI and dashboard
- [x] Enrich subagent fan-out with AgentDefinition metadata
- [x] Add PDF and WordPress HTML export formats
- [x] Enhance dashboard with cost analytics, per-word metrics, budget forecasting
- [x] Write integration tests with mocked SDK
- [x] Write config persistence tests
