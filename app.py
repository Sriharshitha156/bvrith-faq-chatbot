"""
The complete BVRITH FAQ Chatbot -- Day 4 RAG + Day 5 tools/memory/observability.

Run with:
    streamlit run app.py
"""
import os
import sys

import streamlit as st

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from src import config
from src.ingest import build_index
from src.agentic_chain import run_agentic_turn
from src.memory import ConversationMemory
from src.profile_store import (
    get_profile, update_profile, clear_profile, build_personalization_block, PRIVACY_NOTICE,
)
from src.logging_wrapper import SESSION_LOG, session_summary
from src.alerts import validate_input, check_alerts

st.set_page_config(page_title="BVRITH FAQ Chatbot", page_icon="🎓", layout="wide")

DEMO_USER_ID = "streamlit_demo_user"  # single-user demo; swap for real auth in production

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.title("🎓 BVRITH FAQ Bot")
    st.caption("RAG + tools + memory + observability")

    if not config.GITHUB_TOKEN:
        st.error("GITHUB_TOKEN not set (needed for the GPT-4o mini chatbot). "
                  "Export it and restart.")
        st.stop()
    if not config.OPENROUTER_API_KEY:
        st.error("OPENROUTER_API_KEY not set (needed for embeddings). Export it and restart.")
        st.stop()

    # --- Knowledge base status (Day 4, Phase 4) ---
    st.subheader("Knowledge Base")
    with st.spinner("Loading / building index..."):
        try:
            store = build_index(force=False)
            chunk_count = store._collection.count()
        except Exception as e:
            st.error(f"Index build failed: {e}")
            st.stop()
    st.success("🟢 LIVE — index loaded")
    col1, col2 = st.columns(2)
    col1.metric("Chunks", chunk_count)
    col2.metric("Model", "GPT-4o mini")

    top_k = st.slider("Top-K chunks", 2, 10, config.TOP_K)
    section_filter = st.selectbox("Section filter", ["All sections"] + config.SECTIONS)

    st.divider()

    # --- Session stats dashboard (Day 5, Session 3, Exercise 2) ---
    st.subheader("📊 Session Stats")
    stats = session_summary()
    c1, c2 = st.columns(2)
    c1.metric("Queries", stats["total_queries"])
    c2.metric("Errors", stats["error_count"])
    c1.metric("Avg latency (s)", stats["avg_latency"])
    c2.metric("P95 latency (s)", stats["p95_latency"])
    c1.metric("Total cost (USD)", f"${stats['total_cost_usd']:.4f}")
    c2.metric("Total tokens", stats["total_tokens"])

    st.divider()

    # --- User profile / personalization (Day 5, Session 2) ---
    st.subheader("👤 Your Profile")
    if "privacy_notice_shown" not in st.session_state:
        st.info(PRIVACY_NOTICE)
        st.session_state.privacy_notice_shown = True

    profile = get_profile(DEMO_USER_ID)
    st.caption(f"Name: {profile.get('name') or '—'} · "
               f"Branch: {profile.get('branch_interest') or '—'} · "
               f"Detail: {profile.get('detail_level')}")
    if st.button("🗑️ Clear my data"):
        clear_profile(DEMO_USER_ID)
        st.session_state.messages = []
        st.success("Your profile has been deleted.")
        st.rerun()

    st.divider()
    if st.button("🔄 Rebuild index from scratch"):
        with st.spinner("Rebuilding..."):
            build_index(force=True)
        st.rerun()
    if st.button("🧹 Clear conversation"):
        st.session_state.messages = []
        st.session_state.memory = ConversationMemory()
        st.rerun()

# ---------------------------------------------------------------------------
# Main chat area
# ---------------------------------------------------------------------------
st.header("Ask BVRITH FAQ Bot")
st.caption(
    "Ask about admissions, fees, departments, placements, campus facilities, or contact "
    "info. Now with fee/date calculations, memory across turns, and a privacy control "
    "(try typing \"clear my data\")."
)

if "messages" not in st.session_state:
    st.session_state.messages = []
if "memory" not in st.session_state:
    st.session_state.memory = ConversationMemory()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant":
            if msg.get("routing"):
                st.caption(f"Routing: `{msg['routing']}`")
            if msg.get("citations"):
                with st.expander("📎 Sources"):
                    for c in msg["citations"]:
                        st.markdown(f"- **{c['section']}** — `{c['chunk_id']}`")
            if msg.get("refused"):
                st.markdown(":orange-badge[⚠️ REFUSED — not in knowledge base]")
            if msg.get("latency") is not None:
                st.caption(f"⏱ {msg['latency']:.2f}s")
            for w in msg.get("alerts", []):
                st.warning(w)

if prompt := st.chat_input("e.g. What's the total 4-year tuition for CSE with a 15% scholarship?"):
    # --- Exercise 5, Session 2: "Clear my data" as a literal chat command ---
    if prompt.strip().lower() in ("clear my data", "delete my data", "forget me"):
        clear_profile(DEMO_USER_ID)
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.session_state.messages.append({
            "role": "assistant",
            "content": "Your saved profile has been deleted. I'll treat you as a new user from now on.",
        })
        st.rerun()

    # --- Day 5, Session 3, Exercise 3: input length validator ---
    is_valid, rejection = validate_input(prompt)
    if not is_valid:
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.session_state.messages.append({"role": "assistant", "content": rejection})
        st.rerun()

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Retrieving and generating..."):
            profile = get_profile(DEMO_USER_ID)
            personalization = build_personalization_block(profile)
            memory: ConversationMemory = st.session_state.memory

            result = run_agentic_turn(
                prompt,
                history=memory.as_prompt_history(),
                section=section_filter if section_filter != "All sections" else None,
                k=top_k,
                personalization_block=personalization,
            )
        st.markdown(result["answer"])
        st.caption(f"Routing: `{result['routing']}`")

        citations = [
            {"section": c.metadata.get("section"), "chunk_id": c.metadata.get("chunk_id")}
            for c in result["retrieved_chunks"]
        ]
        refused = "don't have that information" in result["answer"].lower()

        with st.expander("📎 Sources"):
            for c in citations:
                st.markdown(f"- **{c['section']}** — `{c['chunk_id']}`")
        if refused:
            st.markdown(":orange-badge[⚠️ REFUSED — not in knowledge base]")
        st.caption(f"⏱ {result['latency_seconds']:.2f}s")

        # --- Day 5, Session 3, Exercise 3: threshold alerts ---
        alerts = []
        if result.get("log_entry"):
            alerts = check_alerts(result["log_entry"], SESSION_LOG)
            for w in alerts:
                st.warning(w)

    memory.add_turn("user", prompt)
    memory.add_turn("assistant", result["answer"])

    st.session_state.messages.append({
        "role": "assistant",
        "content": result["answer"],
        "routing": result["routing"],
        "citations": citations,
        "refused": refused,
        "latency": result["latency_seconds"],
        "alerts": alerts,
    })

    # --- Update the persistent profile with anything new we can infer ---
    # (Lightweight heuristic for the demo -- a production system would use a
    # small extraction call or explicit UI fields instead of string matching.)
    lowered = prompt.lower()
    updates = {}
    for branch in ["cse", "ece", "eee", "csm"]:
        if branch in lowered and ("interested in" in lowered or "my branch" in lowered):
            updates["branch_interest"] = branch.upper()
    if "my name is" in lowered:
        name_part = prompt.split("my name is", 1)[-1].strip().split()[0].strip(".,!")
        updates["name"] = name_part.capitalize()
    if updates:
        update_profile(DEMO_USER_ID, **updates)

    st.rerun()
