# ruff: noqa: I001
"""ARK Cognition Observatory: human learning and observed AI capability."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ark.cognition import AICapabilityTracker, CognitionTracker  # noqa: E402, I001


st.set_page_config(page_title="ARK Cognition Observatory", page_icon="🧠", layout="wide")
st.title("🧠 Cognition Observatory")
st.caption(
    "AI capability measured by repeatable evaluations. Human understanding measured "
    "by explain-backs and recall. No prompts or model responses are stored."
)

ai_tracker = AICapabilityTracker()
human_tracker = CognitionTracker()

st.subheader("AI capability evaluations")
st.info(
    "Levels describe performance on your recorded benchmark tasks only. They do not "
    "reveal a model's training-data size or prove that it learned from your prompts."
)

with st.form("ai_evaluation_form", clear_on_submit=True):
    first, second = st.columns(2)
    with first:
        provider = st.text_input("Provider", value="local")
        model = st.text_input("Exact model/version", placeholder="e.g. model-name-v2")
        benchmark = st.text_input("Benchmark version", value="ark-core-v1")
        category = st.selectbox(
            "Task category",
            ["reasoning", "coding", "math", "writing", "retrieval", "planning", "safety"],
        )
    with second:
        difficulty = st.slider("Task difficulty", min_value=1, max_value=5, value=3)
        passed = st.checkbox("Model passed the evaluation", value=False)
        input_tokens = st.number_input("Input tokens (optional)", min_value=0, value=0)
        output_tokens = st.number_input("Output tokens (optional)", min_value=0, value=0)
    submitted = st.form_submit_button("Record evaluation", type="primary")

if submitted:
    try:
        ai_tracker.record(
            provider=provider,
            model=model,
            benchmark=benchmark,
            category=category,
            difficulty=difficulty,
            passed=passed,
            input_tokens=int(input_tokens) if input_tokens else None,
            output_tokens=int(output_tokens) if output_tokens else None,
        )
    except ValueError as exc:
        st.error(str(exc))
    else:
        st.success("Evaluation recorded locally. No prompt or response text was saved.")

st.subheader("Observed AI levels")
leaderboard = ai_tracker.leaderboard()
if leaderboard:
    st.dataframe(leaderboard, use_container_width=True, hide_index=True)
else:
    st.caption("No AI evaluations recorded yet. Add a few benchmark results to begin.")

st.divider()
st.subheader("Human learning signals")
human = human_tracker.summary()
columns = st.columns(4)
columns[0].metric("Tasks recorded", human["tasks_recorded"])
columns[1].metric("Independent attempts", human["independent_attempts"])
columns[2].metric("Explain-backs", human["explain_backs"])
columns[3].metric("Successful recalls", human["successful_recalls"])

due = human_tracker.due_reviews()
st.subheader("Recall reviews due")
if due:
    st.dataframe(due, use_container_width=True, hide_index=True)
else:
    st.caption("No recall reviews due right now.")

st.caption(
    "These are behavioural learning signals, not an IQ test, medical assessment, "
    "or universal intelligence ranking."
)
