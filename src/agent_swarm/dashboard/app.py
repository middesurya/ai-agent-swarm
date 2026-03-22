"""Streamlit dashboard for AI Agent Swarm."""

from __future__ import annotations

import asyncio
import threading
from pathlib import Path

import streamlit as st

from agent_swarm.config import SwarmConfig
from agent_swarm.output import OutputManager

st.set_page_config(page_title="AI Agent Swarm", page_icon="🐝", layout="wide")

# ---------------------------------------------------------------------------
# Session state initialization
# ---------------------------------------------------------------------------
if "config" not in st.session_state:
    st.session_state.config = SwarmConfig()
if "running" not in st.session_state:
    st.session_state.running = False
if "result" not in st.session_state:
    st.session_state.result = None
if "progress_log" not in st.session_state:
    st.session_state.progress_log = []
if "stream_log" not in st.session_state:
    st.session_state.stream_log = []

config: SwarmConfig = st.session_state.config
output_mgr = OutputManager(config.output_dir)

# ---------------------------------------------------------------------------
# Sidebar navigation
# ---------------------------------------------------------------------------
page = st.sidebar.radio(
    "Navigation",
    ["Generate Content", "History", "Pipeline Monitor", "Settings"],
)


# ---------------------------------------------------------------------------
# Helper: run async pipeline in a thread
# ---------------------------------------------------------------------------
def _run_pipeline_thread(topic: str, content_type: str, from_stage: str | None) -> None:
    """Run the pipeline in a background thread (Streamlit-safe)."""
    from agent_swarm.orchestrator import ContentPipeline

    def progress_cb(stage: str, status: str, cost: float) -> None:
        st.session_state.progress_log.append(
            {"stage": stage, "status": status, "cost": cost}
        )

    def stream_cb(stage: str, text: str) -> None:
        st.session_state.stream_log.append({"stage": stage, "text": text})

    pipeline = ContentPipeline(
        config=config, on_progress=progress_cb, on_stream=stream_cb
    )

    loop = asyncio.new_event_loop()
    try:
        result = loop.run_until_complete(
            pipeline.run(topic=topic, content_type=content_type, from_stage=from_stage)
        )
        output_mgr.save_run(result)
        st.session_state.result = result
    except Exception as exc:
        st.session_state.progress_log.append(
            {"stage": "pipeline", "status": f"error: {exc}", "cost": 0}
        )
    finally:
        loop.close()
        st.session_state.running = False


# ===========================================================================
# PAGE: Generate Content
# ===========================================================================
if page == "Generate Content":
    st.title("Generate Content")

    col1, col2 = st.columns([3, 1])
    with col1:
        topic = st.text_input("Topic", placeholder="e.g., Benefits of remote work")
    with col2:
        content_type = st.selectbox("Content Type", ["all", "blog", "social", "newsletter"])

    col3, col4, col5 = st.columns(3)
    with col3:
        model = st.selectbox("Model", ["sonnet", "opus", "haiku"], index=0)
    with col4:
        max_budget = st.number_input("Max Budget (USD)", min_value=0.1, value=config.max_budget_usd, step=0.5)
    with col5:
        from_stage = st.selectbox(
            "Resume from stage",
            [None, "write", "edit", "seo", "social_media", "newsletter"],
            format_func=lambda x: "Beginning" if x is None else x,
        )

    if st.button("Generate", type="primary", disabled=st.session_state.running):
        if not topic:
            st.warning("Please enter a topic.")
        else:
            st.session_state.running = True
            st.session_state.result = None
            st.session_state.progress_log = []
            st.session_state.stream_log = []
            config.model = model
            config.max_budget_usd = max_budget

            thread = threading.Thread(
                target=_run_pipeline_thread,
                args=(topic, content_type, from_stage),
                daemon=True,
            )
            thread.start()
            st.rerun()

    # Show progress
    if st.session_state.running:
        with st.status("Running pipeline...", expanded=True):
            for entry in st.session_state.progress_log:
                st.write(f"**{entry['stage']}** — {entry['status']} (${entry['cost']:.4f})")

            # Show streaming tokens
            if st.session_state.stream_log:
                with st.expander("Live output", expanded=False):
                    stream_text = "".join(e["text"] for e in st.session_state.stream_log[-100:])
                    st.code(stream_text[:2000], language=None)

            st.info("Pipeline is running. Refresh to see updates.")
            if st.button("Refresh"):
                st.rerun()

    # Show results
    if st.session_state.result:
        result = st.session_state.result
        st.success(f"Done! Cost: ${result.total_cost_usd:.4f} | Time: {result.total_duration_ms / 1000:.1f}s")

        if result.from_cache:
            st.info(f"Stages loaded from cache: {', '.join(result.from_cache)}")

        if result.evaluation:
            st.metric("Quality Score", f"{result.evaluation.overall_score}/10")
            with st.expander("Evaluation Details"):
                st.write("**Strengths:**")
                for s in result.evaluation.strengths:
                    st.write(f"- {s}")
                st.write("**Weaknesses:**")
                for w in result.evaluation.weaknesses:
                    st.write(f"- {w}")
                st.write("**Suggestions:**")
                for s in result.evaluation.suggestions:
                    st.write(f"- {s}")
                st.write(f"**Lesson:** {result.evaluation.lesson_learned}")

        tab_blog, tab_social, tab_newsletter, tab_raw = st.tabs(
            ["Blog Post", "Social Media", "Newsletter", "Raw JSON"]
        )

        with tab_blog:
            if result.seo:
                st.markdown(f"# {result.seo.title}")
                st.caption(f"Meta: {result.seo.meta_description} | Keywords: {', '.join(result.seo.keywords)}")
                st.markdown(result.seo.body)
                st.download_button(
                    "Download Markdown",
                    result.seo.body,
                    file_name=f"{result.seo.slug}.md",
                    mime="text/markdown",
                )

        with tab_social:
            if result.social:
                st.subheader("Twitter/X")
                for tweet in result.social.twitter:
                    st.info(tweet)
                st.subheader("LinkedIn")
                st.write(result.social.linkedin)
                st.subheader("Instagram")
                st.write(result.social.instagram_caption)
                st.write(f"**Hashtags:** {' '.join(result.social.hashtags)}")

        with tab_newsletter:
            if result.newsletter:
                st.write(f"**Subject:** {result.newsletter.subject_line}")
                st.write(f"**Preview:** {result.newsletter.preview_text}")
                st.markdown("---")
                st.html(result.newsletter.body_html)
                st.download_button(
                    "Download HTML",
                    result.newsletter.body_html,
                    file_name="newsletter.html",
                    mime="text/html",
                )

        with tab_raw:
            st.json(result.model_dump(mode="json"))

# ===========================================================================
# PAGE: History
# ===========================================================================
elif page == "History":
    st.title("Run History")

    runs = output_mgr.list_runs(limit=50)
    if not runs:
        st.info("No runs yet. Generate some content first!")
    else:
        for run in runs:
            with st.expander(f"{run['run_id']} — {run['topic'][:60]}"):
                st.write(f"**Type:** {run['content_type']}")
                st.write(f"**Cost:** ${run['total_cost_usd']:.4f}")
                st.write(f"**Date:** {run['timestamp'][:19]}")
                st.write(f"**Path:** `{run['path']}`")

                loaded = output_mgr.load_run(run["run_id"])
                if loaded:
                    st.json(loaded.model_dump(mode="json"))

# ===========================================================================
# PAGE: Pipeline Monitor (enhanced with cost analytics)
# ===========================================================================
elif page == "Pipeline Monitor":
    st.title("Pipeline Monitor")

    # DAG visualization
    st.subheader("Pipeline DAG")
    st.graphviz_chart("""
    digraph pipeline {
        rankdir=LR;
        node [shape=box, style=rounded];
        Research -> Write -> Edit -> SEO;
        SEO -> "Social Media";
        SEO -> Newsletter;
        SEO -> Evaluator [style=dashed];
    }
    """)

    runs = output_mgr.list_runs(limit=20)

    if runs:
        import pandas as pd

        # Load all run data
        all_stage_data = []
        run_summaries = []
        for run in runs:
            loaded = output_mgr.load_run(run["run_id"])
            if loaded:
                run_summaries.append({
                    "run": run["run_id"][:25],
                    "topic": loaded.topic[:40],
                    "total_cost": loaded.total_cost_usd,
                    "total_duration_s": loaded.total_duration_ms / 1000,
                    "word_count": loaded.draft.word_count if loaded.draft else 0,
                    "quality_score": loaded.edited.quality_score if loaded.edited else 0,
                    "eval_score": loaded.evaluation.overall_score if loaded.evaluation else None,
                })
                for sr in loaded.stage_results:
                    all_stage_data.append({
                        "run": run["run_id"][:25],
                        "stage": sr.stage_name,
                        "cost": sr.cost_usd,
                        "duration_s": sr.duration_ms / 1000,
                        "success": sr.success,
                        "retries": sr.retries,
                    })

        # Cost breakdown by stage
        st.subheader("Cost Breakdown by Stage")
        if all_stage_data:
            df = pd.DataFrame(all_stage_data)
            pivot = df.pivot_table(index="run", columns="stage", values="cost", aggfunc="sum", fill_value=0)
            st.bar_chart(pivot)

        # Per-agent cost trends
        st.subheader("Per-Agent Cost Trends")
        if all_stage_data:
            df_trends = pd.DataFrame(all_stage_data)
            trend_pivot = df_trends.pivot_table(index="run", columns="stage", values="cost", aggfunc="sum", fill_value=0)
            st.line_chart(trend_pivot)

        # Duration breakdown
        st.subheader("Stage Duration Breakdown (seconds)")
        if all_stage_data:
            df_dur = pd.DataFrame(all_stage_data)
            dur_pivot = df_dur.pivot_table(index="run", columns="stage", values="duration_s", aggfunc="sum", fill_value=0)
            st.bar_chart(dur_pivot)

        # Cost-per-word and quality metrics
        st.subheader("Cost & Quality Metrics")
        if run_summaries:
            df_summary = pd.DataFrame(run_summaries)

            col1, col2, col3 = st.columns(3)
            with col1:
                avg_cost = df_summary["total_cost"].mean()
                st.metric("Avg Cost per Run", f"${avg_cost:.4f}")
            with col2:
                words_with_cost = df_summary[df_summary["word_count"] > 0]
                if not words_with_cost.empty:
                    cpw = (words_with_cost["total_cost"] / words_with_cost["word_count"]).mean()
                    st.metric("Avg Cost per Word", f"${cpw:.6f}")
                else:
                    st.metric("Avg Cost per Word", "N/A")
            with col3:
                avg_quality = df_summary["quality_score"].mean()
                st.metric("Avg Quality Score", f"{avg_quality:.1f}/10")

        # Budget forecasting
        st.subheader("Budget Forecast")
        if run_summaries:
            avg_cost = df_summary["total_cost"].mean()
            if avg_cost > 0:
                remaining_budget = config.max_budget_usd
                projected_runs = int(remaining_budget / avg_cost)
                st.write(f"At current average cost of ${avg_cost:.4f}/run:")
                st.write(f"Budget of ${remaining_budget:.2f} supports approximately **{projected_runs} runs**")
            else:
                st.write("No cost data available for forecasting.")

        # Success rate by stage
        st.subheader("Stage Success Rate")
        if all_stage_data:
            df_success = pd.DataFrame(all_stage_data)
            success_rates = df_success.groupby("stage")["success"].mean() * 100
            retry_rates = df_success.groupby("stage")["retries"].mean()

            col1, col2 = st.columns(2)
            with col1:
                st.write("**Success Rate (%)**")
                st.dataframe(success_rates.to_frame("success_rate_%").round(1))
            with col2:
                st.write("**Average Retries**")
                st.dataframe(retry_rates.to_frame("avg_retries").round(2))
    else:
        st.info("No runs yet.")

# ===========================================================================
# PAGE: Settings (with .env persistence)
# ===========================================================================
elif page == "Settings":
    st.title("Settings")

    with st.form("settings_form"):
        api_key_status = "Set" if config.anthropic_api_key else "NOT SET"
        st.write(f"**API Key Status:** {api_key_status}")

        new_model = st.selectbox("Default Model", ["sonnet", "opus", "haiku"], index=["sonnet", "opus", "haiku"].index(config.model))
        new_editor_model = st.selectbox("Editor Model", ["opus", "sonnet", "haiku"], index=["opus", "sonnet", "haiku"].index(config.editor_model))
        new_max_turns = st.number_input("Max Turns", value=config.max_turns, min_value=1, max_value=100)
        new_max_budget = st.number_input("Max Budget (USD)", value=config.max_budget_usd, min_value=0.1, step=0.5)
        new_max_retries = st.number_input("Max Retries per Stage", value=config.max_retries, min_value=0, max_value=10)
        new_enable_eval = st.checkbox("Enable Post-Pipeline Evaluation", value=config.enable_evaluation)
        new_output_dir = st.text_input("Output Directory", value=str(config.output_dir))
        new_brand_voice = st.text_input(
            "Brand Voice File",
            value=str(config.brand_voice_file) if config.brand_voice_file else "",
            help="Path to brand voice/style guide file",
        )

        persist = st.checkbox("Save to .env file", value=True, help="Persist settings across sessions")

        if st.form_submit_button("Save"):
            config.model = new_model
            config.editor_model = new_editor_model
            config.max_turns = new_max_turns
            config.max_budget_usd = new_max_budget
            config.max_retries = new_max_retries
            config.enable_evaluation = new_enable_eval
            config.output_dir = Path(new_output_dir)
            if new_brand_voice:
                config.brand_voice_file = Path(new_brand_voice)
            else:
                config.brand_voice_file = None
            st.session_state.config = config

            if persist:
                SwarmConfig.save_to_env("SWARM_MODEL", new_model)
                SwarmConfig.save_to_env("SWARM_EDITOR_MODEL", new_editor_model)
                SwarmConfig.save_to_env("SWARM_MAX_TURNS", str(new_max_turns))
                SwarmConfig.save_to_env("SWARM_MAX_BUDGET_USD", str(new_max_budget))
                SwarmConfig.save_to_env("SWARM_MAX_RETRIES", str(new_max_retries))
                SwarmConfig.save_to_env("SWARM_ENABLE_EVALUATION", str(new_enable_eval))
                SwarmConfig.save_to_env("SWARM_OUTPUT_DIR", new_output_dir)
                if new_brand_voice:
                    SwarmConfig.save_to_env("SWARM_BRAND_VOICE_FILE", new_brand_voice)
                st.success("Settings saved to .env file and session.")
            else:
                st.success("Settings updated for this session only.")
