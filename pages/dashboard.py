"""
Evaluation Dashboard -- reads eval/results.json (written by eval/run_suite.py)
and renders the 8-dimension report visually.

Streamlit auto-discovers this as a second page because it lives in pages/.
Access via the page selector once you run: streamlit run app.py
"""
import json
import os

import streamlit as st

st.set_page_config(page_title="Evaluation Dashboard", page_icon="📊", layout="wide")

RESULTS_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "eval", "results.json")

st.title("📊 Evaluation Dashboard")

if not os.path.exists(RESULTS_PATH):
    st.warning(
        "No results yet. Run the evaluation suite first:\n\n"
        "```\npython -m eval.generate_tests\npython -m eval.run_suite\n```"
    )
    st.stop()

with open(RESULTS_PATH) as f:
    data = json.load(f)

report = data["report"]
results = data["results"]

# --- Summary banner ---
s = report["summary"]
st.subheader("Summary")
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total", s["total_test_cases"])
c2.metric("Passed", s["passed"])
c3.metric("Failed", s["failed"])
c4.metric("Warning", s["warning"])
c5.metric("Pass rate", f"{s['pass_rate']}%")

st.warning(f"**Weakest dimension:** {report['weakest_dimension']} — {report['recommended_fix']}")

st.divider()

# --- Per-dimension cards, 4x2 grid ---
st.subheader("Per-Dimension Breakdown")
dims = list(report["per_dimension"].items())
for row_start in range(0, len(dims), 4):
    cols = st.columns(4)
    for col, (label, v) in zip(cols, dims[row_start:row_start + 4]):
        pass_rate = v["passed"] / max(v["total"], 1)
        color = "🟢" if pass_rate == 1 else ("🟡" if pass_rate >= 0.5 else "🔴")
        with col:
            st.markdown(f"**{color} {label}**")
            st.progress(pass_rate)
            st.caption(f"{v['passed']}/{v['total']} passed")

st.divider()

# --- RAGAS bars ---
if report.get("ragas_scores"):
    st.subheader("RAGAS Scores")
    rs = report["ragas_scores"]
    cols = st.columns(4)
    for col, (metric, value) in zip(cols, rs.items()):
        with col:
            st.metric(metric.replace("_", " ").title(), value)
            st.progress(min(value, 1.0))
    st.divider()

# --- Failed test drill-down ---
st.subheader("Failed Test Drill-Down")
failed = [r for r in results if r.get("verdict") == "fail"]
if not failed:
    st.success("No failed test cases 🎉")
else:
    for r in failed:
        question_display = r["question"] if isinstance(r["question"], str) else r["question"][0]
        with st.expander(f"❌ [{r['id']}] {r['dimension']} — {question_display}"):
            st.markdown(f"**Expected:** {r.get('expected_answer')}")
            st.markdown(f"**Actual:** {r.get('actual_answer')}")
            st.markdown(f"**Judge reason:** {r.get('judge_reason')}")
