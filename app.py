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

st.set_page_config(page_title="BVRITH FAQ Chatbot", page_icon=":material/school:", layout="wide")

if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False


def _theme_css():
    if st.session_state.dark_mode:
        return """<style>
    .stApp, .stApp header, div[data-testid="stToolbar"] { background-color: #0F172A !important; color: #E2E8F0 !important; }
    .stSidebar { background: linear-gradient(180deg, #0F172A, #1E293B) !important; }
    .stSidebar * { color: #E2E8F0 !important; }
    .stChatMessage { background-color: #1E293B !important; color: #E2E8F0 !important; border-radius: 0.75rem !important; box-shadow: 0 1px 4px rgba(0,0,0,0.25) !important; padding: 0.75rem 1rem !important; margin-bottom: 0.75rem !important; }
    p, h1, h2, h3, h4, h5, h6, span, label, div[data-testid="stMetricValue"], div[data-testid="stMetricLabel"] { color: #E2E8F0 !important; }
    .stButton button { border-color: #475569 !important; color: #E2E8F0 !important; }
    input, textarea, select, div[data-baseweb="select"] > div { background-color: #1E293B !important; color: #E2E8F0 !important; border-color: #475569 !important; }
    div.stTabs [data-baseweb="tab"] { color: #94A3B8 !important; }
    div.stTabs [aria-selected="true"] { color: #60A5FA !important; }
    .citation-pill { display: inline-block; background: #312E81; color: #C7D2FE; font-size: 0.7rem; padding: 0.15rem 0.5rem; border-radius: 1rem; margin: 0.15rem; border: 1px solid #4338CA; }
    div[data-testid="stChatInput"] { position: sticky !important; bottom: 0; background: #0F172A !important; padding: 0.75rem 0 !important; z-index: 100 !important; border-top: 1px solid #334155 !important; }
    div[data-testid="stChatInput"] textarea { background: #1E293B !important; color: #E2E8F0 !important; }
    .welcome-hero { text-align: center; padding: 3rem 1rem 2rem; max-width: 600px; margin: 0 auto; }
    .welcome-hero h2 { font-size: 1.5rem; margin-bottom: 0.25rem; }
    .welcome-hero p { color: #94A3B8; font-size: 0.9rem; margin-bottom: 1.5rem; }
    .gradient-header { background: linear-gradient(135deg, #1E3A5F, #3B82F6); padding: 1.25rem 1.5rem; border-radius: 0.75rem; color: white; margin-bottom: 1rem; }
    .gradient-header h1 { margin: 0; font-size: 1.5rem; color: white !important; }
    .gradient-header p { margin: 0.15rem 0 0; opacity: 0.85; font-size: 0.85rem; color: white !important; }
    </style>"""
    return """<style>
    .stApp { background: #F8FAFC; }
    .stSidebar { background: linear-gradient(180deg, #1E3A5F, #15294A) !important; }
    .stSidebar * { color: #E2E8F0 !important; }
    .stChatMessage { background: white !important; border-radius: 0.75rem !important; box-shadow: 0 1px 4px rgba(0,0,0,0.08) !important; padding: 0.75rem 1rem !important; margin-bottom: 0.75rem !important; }
    .citation-pill { display: inline-block; background: #E0E7FF; color: #4338CA; font-size: 0.7rem; padding: 0.15rem 0.5rem; border-radius: 1rem; margin: 0.15rem; border: 1px solid #C7D2FE; white-space: nowrap; }
    div[data-testid="stChatInput"] { position: sticky !important; bottom: 0; background: #F8FAFC !important; padding: 0.75rem 0 !important; z-index: 100 !important; border-top: 1px solid #E2E8F0 !important; }
    .welcome-hero { text-align: center; padding: 3rem 1rem 2rem; max-width: 600px; margin: 0 auto; }
    .welcome-hero .logo-icon { font-size: 3rem; margin-bottom: 0.5rem; }
    .welcome-hero h2 { font-size: 1.5rem; margin-bottom: 0.25rem; color: #1E293B !important; }
    .welcome-hero p { color: #64748B; font-size: 0.9rem; margin-bottom: 1.5rem; }
    .gradient-header { background: linear-gradient(135deg, #1E3A5F, #3B82F6); padding: 1.25rem 1.5rem; border-radius: 0.75rem; color: white; margin-bottom: 1rem; }
    .gradient-header h1 { margin: 0; font-size: 1.5rem; color: white !important; }
    .gradient-header p { margin: 0.15rem 0 0; opacity: 0.85; font-size: 0.85rem; color: white !important; }
    </style>"""


st.markdown(_theme_css(), unsafe_allow_html=True)

DEMO_USER_ID = "streamlit_demo_user"  # single-user demo; swap for real auth in production

SUGGESTION_POOL = {
    "admissions": [
        ":material/calendar_today: When is the application deadline?",
        ":material/description: What documents are needed for admission?",
        ":material/account_balance: What are the eligibility criteria?",
    ],
    "fee": [
        ":material/account_balance: How can I pay fees online?",
        ":material/description: Is there a scholarship program?",
        ":material/calendar_today: What is the fee payment schedule?",
    ],
    "placement": [
        ":material/business: Which companies visit for placements?",
        ":material/trending_up: What is the highest package offered?",
        ":material/school: How many students got placed last year?",
    ],
    "department": [
        ":material/school: What departments are available?",
        ":material/account_balance: What are the fees for CSE?",
        ":material/business: Tell me about ECE department",
    ],
    "contact": [
        ":material/call: What is the college phone number?",
        ":material/mail: What is the college email?",
        ":material/location_on: Where is the college located?",
    ],
    "general": [
        ":material/account_balance: What are the fees for CSE?",
        ":material/calendar_today: When do admissions start?",
        ":material/business: Tell me about placement records",
        ":material/school: Which departments are available?",
        ":material/call: What is the contact info?",
    ],
}


def _suggestions_for(routing: str) -> list[str]:
    r = routing.lower()
    if "admission" in r:
        keys = ["admissions", "general"]
    elif "fee" in r or "scholarship" in r:
        keys = ["fee", "general"]
    elif "placement" in r:
        keys = ["placement", "general"]
    elif "department" in r or any(b in r for b in ["cse", "ece", "eee", "csm"]):
        keys = ["department", "general"]
    elif "contact" in r:
        keys = ["contact", "general"]
    else:
        keys = ["general"]
    seen = set()
    result = []
    for k in keys:
        for s in SUGGESTION_POOL[k]:
            if s not in seen:
                seen.add(s)
                result.append(s)
    return result[:4]

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("""
    <div style="text-align:center; padding: 0.5rem 0 1rem; border-bottom: 1px solid rgba(255,255,255,0.15); margin-bottom: 1rem;">
        <div style="font-size:2rem; margin-bottom:0.25rem;">🎓</div>
        <div style="font-size:1.1rem; font-weight:600;">BVRITH FAQ Bot</div>
        <div style="font-size:0.75rem; opacity:0.7;">RAG · Tools · Memory</div>
    </div>
    """, unsafe_allow_html=True)

    if not config.GITHUB_TOKEN:
        st.error("GITHUB_TOKEN not set (needed for the GPT-4o mini chatbot). "
                  "Export it and restart.")
        st.stop()
    if not config.OPENROUTER_API_KEY:
        st.error("OPENROUTER_API_KEY not set (needed for embeddings). Export it and restart.")
        st.stop()

    # --- Knowledge base status ---
    st.subheader(":material/database: Knowledge base")
    with st.spinner("Loading / building index..."):
        try:
            store = build_index(force=False)
            chunk_count = store._collection.count()
        except Exception as e:
            st.error(f"Index build failed: {e}")
            st.stop()
    st.success("Index loaded", icon=":material/check_circle:")
    col1, col2 = st.columns(2)
    col1.metric("Chunks", chunk_count)
    col2.metric("Model", "GPT-4o mini")

    top_k = st.slider("Top-K chunks", 2, 10, config.TOP_K)
    section_filter = st.selectbox("Section filter", ["All sections"] + config.SECTIONS)

    st.space("small")

    # --- Session stats dashboard ---
    st.subheader(":material/query_stats: Session stats")
    stats = session_summary()
    c1, c2 = st.columns(2)
    c1.metric("Queries", stats["total_queries"])
    c2.metric("Errors", stats["error_count"])
    c1.metric("Avg latency (s)", stats["avg_latency"])
    c2.metric("P95 latency (s)", stats["p95_latency"])
    c1.metric("Total cost (USD)", f"${stats['total_cost_usd']:.4f}")
    c2.metric("Total tokens", stats["total_tokens"])

    st.space("small")

    # --- User profile / personalization ---
    st.subheader(":material/person: Your profile")
    if "privacy_notice_shown" not in st.session_state:
        st.info(PRIVACY_NOTICE, icon=":material/info:")
        st.session_state.privacy_notice_shown = True

    profile = get_profile(DEMO_USER_ID)
    st.caption(f"Name: {profile.get('name') or '—'} · "
               f"Branch: {profile.get('branch_interest') or '—'} · "
               f"Detail: {profile.get('detail_level')}")
    if st.button(":material/delete_forever: Clear my data"):
        clear_profile(DEMO_USER_ID)
        st.session_state.messages = []
        st.toast("Profile and conversation cleared", icon="🗑️")
        st.rerun()

    st.space("small")
    if st.button(":material/refresh: Rebuild index"):
        with st.spinner("Rebuilding..."):
            build_index(force=True)
        st.toast("Index rebuilt", icon="✅")
        st.rerun()
    if st.button(":material/delete_sweep: Clear conversation"):
        st.session_state.messages = []
        st.session_state.memory = ConversationMemory()
        st.toast("Conversation cleared", icon="🗑️")
        st.rerun()

    st.divider()
    dark = st.toggle(":material/dark_mode: Dark mode", value=st.session_state.dark_mode, key="dark_toggle")
    if dark != st.session_state.dark_mode:
        st.session_state.dark_mode = dark
        st.rerun()

# ---------------------------------------------------------------------------
# Main chat area
# ---------------------------------------------------------------------------
st.markdown("""
<div class="gradient-header">
    <h1>🎓 BVRITH FAQ Assistant</h1>
    <p>Ask about admissions · fees · departments · placements · campus facilities · contact info</p>
</div>
""", unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []
if "memory" not in st.session_state:
    st.session_state.memory = ConversationMemory()

# --- Welcome hero for new conversations ---
INITIAL_SUGGESTIONS = [
    ":material/account_balance: What are the fees for CSE?",
    ":material/calendar_today: When do admissions start?",
    ":material/business: Tell me about placement records",
    ":material/school: Which departments are available?",
]
if not st.session_state.messages:
    st.markdown("""
    <div class="welcome-hero">
        <div class="logo-icon">🎓</div>
        <h2>Welcome to BVRITH FAQ Bot</h2>
        <p>Your AI assistant for admissions, fees, placements, departments &amp; more — powered by RAG</p>
    </div>
    """, unsafe_allow_html=True)
    selected = st.pills("Try asking:", INITIAL_SUGGESTIONS, label_visibility="collapsed", key="suggestion_pills")
    if selected:
        st.session_state.pending_prompt = selected
        st.rerun()

for msg in st.session_state.messages:
    avatar = ":material/person:" if msg["role"] == "user" else ":material/psychology:"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])
        if msg["role"] == "assistant":
            meta_cols = st.columns([1, 1, 4])
            if msg.get("routing"):
                meta_cols[0].badge(f"route: {msg['routing']}", color="blue")
            if msg.get("refused"):
                meta_cols[1].badge("not in knowledge base", color="orange")
            if msg.get("latency") is not None:
                meta_cols[2].markdown(f":gray[{msg['latency']:.2f}s]")
            if msg.get("citations"):
                pills = " ".join(f'<span class="citation-pill">📄 {c["section"]}</span>' for c in msg["citations"])
                st.markdown(f"<div style='margin-top:0.5rem'>{pills}</div>", unsafe_allow_html=True)
            for w in msg.get("alerts", []):
                st.warning(w, icon=":material/warning:")

# --- Suggested follow-up questions after the last assistant reply ---
if st.session_state.messages and st.session_state.messages[-1]["role"] == "assistant":
    suggestions = st.session_state.messages[-1].get("suggestions", [])
    if suggestions:
        key = f"followup_{len(st.session_state.messages)}"
        selected = st.pills("Suggested next questions:", suggestions, key=key, label_visibility="collapsed")
        if selected:
            st.session_state.pending_prompt = selected
            st.rerun()

# --- Check for pending prompt from suggestion clicks ---
if "pending_prompt" in st.session_state:
    prompt = st.session_state.pop("pending_prompt")
elif prompt := st.chat_input("e.g. What's the total 4-year tuition for CSE with a 15% scholarship?"):
    # --- Exercise 5, Session 2: "Clear my data" as a literal chat command ---
    if prompt.strip().lower() in ("clear my data", "delete my data", "forget me"):
        clear_profile(DEMO_USER_ID)
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.session_state.messages.append({
            "role": "assistant",
            "content": "Your saved profile has been deleted. I'll treat you as a new user from now on.",
            "suggestions": _suggestions_for("general"),
        })
        st.rerun()

    # --- Day 5, Session 3, Exercise 3: input length validator ---
    is_valid, rejection = validate_input(prompt)
    if not is_valid:
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.session_state.messages.append({
            "role": "assistant",
            "content": rejection,
            "suggestions": _suggestions_for("general"),
        })
        st.rerun()

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar=":material/person:"):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar=":material/psychology:"):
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
        meta_cols = st.columns([1, 1, 4])
        meta_cols[0].badge(f"route: {result['routing']}", color="blue")

        citations = [
            {"section": c.metadata.get("section"), "chunk_id": c.metadata.get("chunk_id")}
            for c in result["retrieved_chunks"]
        ]
        refused = "don't have that information" in result["answer"].lower()

        if refused:
            meta_cols[1].badge("not in knowledge base", color="orange")
        meta_cols[2].markdown(f":gray[{result['latency_seconds']:.2f}s]")

        if citations:
            pills = " ".join(f'<span class="citation-pill">📄 {c["section"]}</span>' for c in citations)
            st.markdown(f"<div style='margin-top:0.5rem'>{pills}</div>", unsafe_allow_html=True)

        # --- Day 5, Session 3, Exercise 3: threshold alerts ---
        alerts = []
        if result.get("log_entry"):
            alerts = check_alerts(result["log_entry"], SESSION_LOG)
            for w in alerts:
                st.warning(w, icon=":material/warning:")

    memory.add_turn("user", prompt)
    memory.add_turn("assistant", result["answer"])

    suggestions = _suggestions_for(result["routing"])
    st.session_state.messages.append({
        "role": "assistant",
        "content": result["answer"],
        "routing": result["routing"],
        "citations": citations,
        "refused": refused,
        "latency": result["latency_seconds"],
        "alerts": alerts,
        "suggestions": suggestions,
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
