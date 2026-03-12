"""Tests for OutputManager."""

import json
from pathlib import Path

import pytest

from agent_swarm.models import PipelineResult, ResearchResult, SEOContent, StageResult
from agent_swarm.output import OutputManager


@pytest.fixture
def tmp_output(tmp_path):
    return OutputManager(tmp_path / "output")


@pytest.fixture
def sample_result():
    return PipelineResult(
        topic="Test Topic",
        content_type="blog",
        research=ResearchResult(
            topic="Test Topic",
            key_findings=["Finding 1"],
            sources=["https://example.com"],
            raw_notes="Notes",
        ),
        seo=SEOContent(
            title="Test Title",
            meta_description="A test post",
            body="# Test\n\nBody content.",
            keywords=["test"],
            slug="test-topic",
        ),
        stage_results=[
            StageResult(stage_name="research", cost_usd=0.01, duration_ms=100),
            StageResult(stage_name="seo", cost_usd=0.02, duration_ms=200),
        ],
        total_cost_usd=0.03,
        total_duration_ms=300,
    )


def test_save_and_load(tmp_output, sample_result):
    run_dir = tmp_output.save_run(sample_result)
    assert run_dir.exists()
    assert (run_dir / "metadata.json").exists()
    assert (run_dir / "research.md").exists()
    assert (run_dir / "blog-post.md").exists()

    loaded = tmp_output.load_run(run_dir.name)
    assert loaded is not None
    assert loaded.topic == "Test Topic"
    assert loaded.total_cost_usd == 0.03


def test_list_runs(tmp_output, sample_result):
    tmp_output.save_run(sample_result)
    runs = tmp_output.list_runs()
    assert len(runs) == 1
    assert runs[0]["topic"] == "Test Topic"


def test_load_nonexistent(tmp_output):
    assert tmp_output.load_run("nonexistent") is None


def test_list_empty(tmp_output):
    assert tmp_output.list_runs() == []


def test_metadata_json_valid(tmp_output, sample_result):
    run_dir = tmp_output.save_run(sample_result)
    meta = json.loads((run_dir / "metadata.json").read_text(encoding="utf-8"))
    assert meta["topic"] == "Test Topic"
    assert "stage_results" in meta
