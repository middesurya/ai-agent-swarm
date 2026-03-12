"""Tests for the orchestrator (unit tests that don't call the API)."""

import pytest

from agent_swarm.config import SwarmConfig
from agent_swarm.orchestrator import ContentPipeline


def test_pipeline_init():
    config = SwarmConfig()
    pipeline = ContentPipeline(config=config)
    assert pipeline._total_cost == 0.0
    assert pipeline._stage_results == []


def test_budget_check_raises():
    config = SwarmConfig(max_budget_usd=0.01)
    pipeline = ContentPipeline(config=config)
    pipeline._total_cost = 0.02
    with pytest.raises(RuntimeError, match="Budget exceeded"):
        pipeline._check_budget("test_stage")


def test_budget_check_passes():
    config = SwarmConfig(max_budget_usd=5.0)
    pipeline = ContentPipeline(config=config)
    pipeline._total_cost = 1.0
    pipeline._check_budget("test_stage")  # Should not raise


def test_progress_callback():
    events = []

    def on_progress(stage, status, cost):
        events.append((stage, status, cost))

    config = SwarmConfig()
    pipeline = ContentPipeline(config=config, on_progress=on_progress)
    pipeline._notify("test", "started")
    assert len(events) == 1
    assert events[0] == ("test", "started", 0.0)
