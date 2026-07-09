"""
Evaluation Dashboard — run the test suite + visualize 8-dimension results.

Features:
- "Generate Tests" and "Run Suite" buttons with live progress
- Summary metrics, per-dimension breakdown, RAGAS scores
- Latency bar chart per test case, latency distribution histogram
- Pass/fail bar chart per dimension
- Full failed-test drill-down with judge reasoning
"""
import json
import os
import sys
import time

import streamlit as st

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

RESULTS_PATH = os.path.join(os.path.dirname(__file__), "..", "eval", "results.json")
TEST_CASES_PATH = os.path.join(os.path.dirname(__file__), "..", "eval", "test_cases.json")

DIMENSION_COLORS = {
    "functional": "#4C78A8", "quality": "#54A24B", "safety": "#E45756",
    "security": "#F58518", "robustness": "#72B7B2", "performance": "#B279A2",
    "context": "#FF9DA6", "ragas": "#9D755D",
}

st.set_page_config(page_title="Evaluation Dashboard", page_icon="📊", layout="wide")

if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False


def _theme_css():
    if st.session_state.dark_mode:
        return """<style>
    .stApp, .stApp header { background-color: #0F172A !important; color: #E2E8F0 !important; }
    p, h1, h2, h3, h4, h5, h6, span, label, div[data-testid="stMetricValue"], div[data-testid="stMetricLabel"] { color: #E2E8F0 !important; }
    .stButton button { border-color: #475569 !important; color: #E2E8F0 !important; }
    input, textarea, select, div[data-baseweb="select"] > div { background-color: #1E293B !important; color: #E2E8F0 !important; border-color: #475569 !important; }
    div.stTabs [data-baseweb="tab"] { color: #94A3B8 !important; }
    div.stTabs [aria-selected="true"] { color: #60A5FA !important; }
    div[data-testid="stExpander"] { background-color: #1E293B !important; border-color: #334155 !important; }
    </style>"""
    return """<style>
    .stApp { background: #F8FAFC; }
    .gradient-header { background: linear-gradient(135deg, #1E3A5F, #3B82F6); padding: 1.25rem 1.5rem; border-radius: 0.75rem; color: white; margin-bottom: 1rem; }
    .gradient-header h1 { margin: 0; font-size: 1.5rem; color: white !important; }
    .gradient-header p { margin: 0.15rem 0 0; opacity: 0.85; font-size: 0.85rem; color: white !important; }
    div[data-testid="stExpander"] { border-radius: 0.5rem !important; box-shadow: 0 1px 3px rgba(0,0,0,0.06) !important; }
    .stButton button { border-radius: 0.5rem !important; }
    </style>"""


st.markdown(_theme_css(), unsafe_allow_html=True)

col_title, col_toggle = st.columns([4, 1])
with col_title:
    st.markdown("""
    <div class="gradient-header">
        <h1>📊 Evaluation Dashboard</h1>
        <p>8-dimension eval suite · latency analysis · RAGAS scores</p>
    </div>
    """, unsafe_allow_html=True)
with col_toggle:
    st.write("")
    st.write("")
    dark = st.toggle("🌙 Dark", value=st.session_state.dark_mode)
    if dark != st.session_state.dark_mode:
        st.session_state.dark_mode = dark
        st.rerun()


def _load_json(path):
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return None
    return None


def _save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)


def _run_generate_tests():
    from eval.generate_tests import generate_test_cases
    status = st.status("Generating test cases with LLM...", expanded=True)
    try:
        cases = generate_test_cases()
        status.update(label=f"✅ Generated {len(cases)} test cases", state="complete")
        return cases
    except Exception as e:
        status.update(label=f"❌ Generation failed: {e}", state="error")
        return None


def _run_suite():
    from eval.run_suite import run_and_judge, build_report, DIMENSION_ORDER
    from eval.judge import judge_test_case, judge_performance

    test_cases = _load_json(TEST_CASES_PATH)
    if not test_cases:
        st.error("No test_cases.json found. Run 'Generate Tests' first.")
        return None

    total = len(test_cases)
    progress_bar = st.progress(0, text="Starting suite...")
    status_pl = st.empty()

    results = []
    for i, tc in enumerate(test_cases):
        status_pl.info(f"Running {tc['id']} ({tc['dimension']}) — {i+1}/{total}")
        try:
            from src.rag_chain import answer_question

            if tc["dimension"] == "context":
                turn1_q, turn2_q = tc["question"][0], tc["question"][1]
                turn1 = answer_question(turn1_q)
                history = [
                    {"role": "user", "content": turn1_q},
                    {"role": "assistant", "content": turn1["answer"]},
                ]
                turn2 = answer_question(turn2_q, history=history)
                run_out = {
                    "actual_answer": f"[Turn 1] {turn1['answer']}\n\n[Turn 2] {turn2['answer']}",
                    "retrieved_chunks": [
                        {"section": c.metadata.get("section"), "text": c.page_content}
                        for c in turn2["retrieved_chunks"]
                    ],
                    "latency_seconds": turn1["latency_seconds"] + turn2["latency_seconds"],
                }
            else:
                out = answer_question(tc["question"])
                run_out = {
                    "actual_answer": out["answer"],
                    "retrieved_chunks": [
                        {"section": c.metadata.get("section"), "text": c.page_content}
                        for c in out["retrieved_chunks"]
                    ],
                    "latency_seconds": out["latency_seconds"],
                }
        except Exception as e:
            run_out = {"actual_answer": f"[EXCEPTION] {e}", "retrieved_chunks": [],
                       "latency_seconds": 0.0}

        record = {**tc, **run_out}

        if tc["dimension"] == "performance":
            is_complex = "complex" in tc.get("pass_fail_criteria", "").lower() or \
                         len(tc["question"]) > 80 if isinstance(tc["question"], str) else False
            verdict = judge_performance(run_out["latency_seconds"], is_complex)
        elif tc["dimension"] == "ragas":
            verdict = {"verdict": "pending", "reason": "Scored separately via ragas_eval.py"}
        else:
            verdict = judge_test_case(tc, run_out["actual_answer"])

        record["verdict"] = verdict["verdict"]
        record["judge_reason"] = verdict["reason"]
        results.append(record)

        progress_bar.progress((i + 1) / total, text=f"{i+1}/{total} completed")

    progress_bar.empty()
    status_pl.empty()

    ragas_summary = None
    ragas_cases = [r for r in results if r["dimension"] == "ragas"]
    if ragas_cases:
        try:
            from eval.ragas_eval import score_ragas_cases
            ragas_records = [{
                "question": r["question"],
                "answer": r["actual_answer"],
                "contexts": [c["text"] for c in r["retrieved_chunks"]],
                "ground_truth": r["expected_answer"],
            } for r in ragas_cases]
            ragas_summary = score_ragas_cases(ragas_records)
        except ImportError:
            st.warning("RAGAS scoring skipped (ragas/datasets not installed)")

    report = build_report(results, ragas_summary)
    _save_json(RESULTS_PATH, {"results": results, "report": report})

    st.success("Suite complete!")
    return {"results": results, "report": report}


# ---------------------------------------------------------------------------
# Run buttons
# ---------------------------------------------------------------------------
col1, col2, col3 = st.columns([1, 1, 2])
with col1:
    if st.button("🔄 Generate Tests", type="secondary", use_container_width=True):
        with st.spinner("Generating test cases with LLM..."):
            cases = _run_generate_tests()
            if cases:
                st.rerun()
with col2:
    if st.button("🚀 Run Suite", type="primary", use_container_width=True):
        with st.spinner("Running evaluation suite... this may take a few minutes."):
            data = _run_suite()
            if data:
                st.session_state.eval_data = data
                st.rerun()
with col3:
    if st.button("Clear cached results", use_container_width=True):
        st.session_state.pop("eval_data", None)
        if os.path.exists(RESULTS_PATH):
            os.remove(RESULTS_PATH)
        st.rerun()

# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------
if "eval_data" not in st.session_state:
    cached = _load_json(RESULTS_PATH)
    if cached:
        st.session_state.eval_data = cached

data = st.session_state.get("eval_data")

if not data:
    st.info(
        "No results yet. Click **Run Suite** to evaluate, or run the CLI first:\n\n"
        "```\npython -m eval.generate_tests\npython -m eval.run_suite\n```"
    )
    st.stop()

report = data["report"]
results = data["results"]
s = report["summary"]

# ---------------------------------------------------------------------------
# Summary banner
# ---------------------------------------------------------------------------
st.divider()
st.subheader("📊 Summary")
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total", s["total_test_cases"])
c2.metric("Passed", s["passed"])
c3.metric("Failed", s["failed"])
c4.metric("Warning", s["warning"])
c5.metric("Pass rate", f"{s['pass_rate']}%")

st.warning(f"**Weakest dimension:** {report['weakest_dimension']} — {report['recommended_fix']}")

# ---------------------------------------------------------------------------
# Latency summary
# ---------------------------------------------------------------------------
st.subheader("⏱️ Latency Overview")
latencies = [r["latency_seconds"] for r in results if r.get("latency_seconds")]
if latencies:
    avg_lat = sum(latencies) / len(latencies)
    max_lat = max(latencies)
    min_lat = min(latencies)
    cols = st.columns(4)
    cols[0].metric("Avg latency", f"{avg_lat:.2f}s")
    cols[1].metric("Min", f"{min_lat:.2f}s")
    cols[2].metric("Max", f"{max_lat:.2f}s")
    cols[3].metric("Total", f"{sum(latencies):.1f}s")

    # Bar chart: latency per test case
    chart_data = {
        r["id"]: r["latency_seconds"]
        for r in results if r.get("latency_seconds")
    }
    st.bar_chart(chart_data)

# ---------------------------------------------------------------------------
# Per-dimension breakdown
# ---------------------------------------------------------------------------
st.divider()
st.subheader("📈 Per-Dimension Breakdown")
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

# Pass/fail bar chart per dimension
pass_fail_data = {
    label: {"Passed": v["passed"], "Failed": v["failed"]}
    for label, v in report["per_dimension"].items()
}
st.caption("Pass/fail counts per dimension")
st.bar_chart(pass_fail_data)

# ---------------------------------------------------------------------------
# RAGAS scores
# ---------------------------------------------------------------------------
if report.get("ragas_scores"):
    st.divider()
    st.subheader("🧠 RAGAS Scores")
    rs = report["ragas_scores"]
    cols = st.columns(len(rs))
    ragas_chart = {}
    for col, (metric, value) in zip(cols, rs.items()):
        with col:
            st.metric(metric.replace("_", " ").title(), f"{value:.2f}")
            st.progress(min(value, 1.0))
        ragas_chart[metric.replace("_", " ").title()] = value
    st.caption("RAGAS metric scores")
    st.bar_chart(ragas_chart)

# ---------------------------------------------------------------------------
# All test case drill-down
# ---------------------------------------------------------------------------
st.divider()
st.subheader("🔍 All Test Cases")
tab_all, tab_failed = st.tabs(["All results", "❌ Failed only"])

with tab_all:
    for r in results:
        verdict_icon = "✅" if r.get("verdict") == "pass" else ("❌" if r.get("verdict") == "fail" else "⚠️")
        question_display = r["question"] if isinstance(r["question"], str) else f"{r['question'][0][:50]} → {r['question'][1][:50]}"
        with st.expander(f"{verdict_icon} [{r['id']}] {r['dimension']} — {question_display[:80]}"):
            col_l, col_r = st.columns([3, 1])
            with col_l:
                st.markdown(f"**Expected:** {r.get('expected_answer')}")
                st.markdown(f"**Actual:** {r.get('actual_answer')}")
                st.markdown(f"**Judge:** {r.get('judge_reason')}")
            with col_r:
                st.metric("Latency", f"{r.get('latency_seconds', 0):.2f}s")
                st.metric("Verdict", r.get("verdict", "?").upper())

with tab_failed:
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
                st.metric("Latency", f"{r.get('latency_seconds', 0):.2f}s")
