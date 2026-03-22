# Lessons Learned

## Architecture Decisions
- Sequential pipeline with fan-out for social+newsletter keeps costs predictable
- Pydantic models as output schemas ensure type-safe data flow between agents
- Retry with exponential backoff at the stage level provides resilience without complicating the pipeline
- Stage-level caching using the output directory avoids a separate cache layer
- Config persistence to .env allows both CLI and dashboard to share settings durably

## Gotchas
- Fan-out stages should be selectively launched based on content_type, not always both
- Budget checks must happen before each stage, not just at pipeline start
- Streaming callbacks need to handle missing `text` attributes on non-text messages
- Mock SDK responses need `__class__ = ResultMessage` to pass isinstance checks in tests
- Include more real-world examples (score: 8/10, topic: AI in healthcare)
- Include more real-world examples (score: 8/10, topic: AI in healthcare)
