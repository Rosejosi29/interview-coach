"""
Interview Prep Coach - Streamlit frontend (dashboard-style dark UI).

Run locally with:
    uv run streamlit run app.py

Requires OPENROUTER_API_KEY to be set in your environment (or a .env file).
"""

import asyncio
import tempfile
import uuid
from pathlib import Path

import streamlit as st
from agents import Runner
from agents.memory import SQLiteSession

import storage
from config import configure_openrouter
from coach_agents import triage_agent
from coach_tools.parsers import parse_job_description_file, parse_resume_file
from coach_tools.stats import get_session_stats

st.set_page_config(page_title="Interview Prep Coach", page_icon="🎯", layout="wide")

CSS = """
<style>
header[data-testid="stHeader"] { visibility: hidden; height: 0; }

/* --- App shell: lock the whole page to the viewport, no page-level scroll.
   Only individual columns (and the chat box within center_col) scroll
   internally. This is what keeps the chat input always in view. --- */
html, body { overflow-y: auto; }
[data-testid="stAppViewContainer"] { height: 100vh; height: 100dvh; overflow-y: auto; }
[data-testid="stMainBlockContainer"] {
  height: 100vh; height: 100dvh; overflow-y: auto; display: flex; flex-direction: column;
  padding-top: 0.5rem; padding-bottom: 0.5rem; max-width: 100%;
}
[data-testid="stHorizontalBlock"] { flex: 1 1 auto; min-height: 0; }
[data-testid="stColumn"] { height: 100%; overflow-y: auto; }
[data-testid="stColumn"] [data-testid="stVerticalBlock"] { gap: 0.5rem; }

@media (max-width: 640px) {
  html, body, [data-testid="stAppViewContainer"], [data-testid="stMainBlockContainer"] {
    height: auto !important; overflow: visible !important;
  }
  [data-testid="stHorizontalBlock"] { flex: none !important; }
  [data-testid="stColumn"] { height: auto !important; overflow: visible !important; }
}

.header-row { display: flex; justify-content: space-between; align-items: center;
  padding-bottom: 12px; margin-bottom: 8px; border-bottom: 1px solid #2a2a2e; flex-shrink: 0; }
.header-title { font-size: 18px; font-weight: 600; margin: 0; }
.header-subtitle { font-size: 12px; color: #9a9aa2; margin: 0; }
.header-breadcrumb { font-size: 11px; color: #a996f7; margin: 0; text-transform: uppercase;
  letter-spacing: 0.03em; }
.header-session { font-size: 15px; font-weight: 600; margin: 0; display: inline-block;
  margin-right: 8px; }
.track-badge { display: inline-block; font-size: 11px; padding: 2px 10px; border-radius: 10px;
  background: #3a2f66; color: #c9bdf7; vertical-align: middle; }
.avatar-badge { width: 30px; height: 30px; border-radius: 50%; background: #7c6df0; color: white;
  display: flex; align-items: center; justify-content: center; font-weight: 600; font-size: 13px; }

.section-label { font-size: 11px; font-weight: 600; color: #8a8a92; text-transform: uppercase;
  letter-spacing: 0.04em; margin: 18px 0 8px; }

.session-card { background: #1a1a1e; border: 1px solid #2a2a2e; border-radius: 10px;
  padding: 10px 12px; margin-bottom: 8px; }
.session-card.active { border-color: #7c6df0; background: #211d3a; }
.session-card-title { font-size: 13px; font-weight: 600; margin: 0; }
.session-card-sub { font-size: 11px; color: #9a9aa2; margin: 2px 0 6px; }
.status-pill { font-size: 10px; padding: 1px 8px; border-radius: 8px; }
.status-active { background: #2f5133; color: #8fe39c; }
.status-paused { background: #574a24; color: #f0c96b; }
.status-completed { background: #2a3a52; color: #8ab6f0; }

div[data-testid="stButton"] button { border-radius: 16px !important; font-size: 12px !important;
  padding: 4px 14px !important; background: #1a1a1e !important; border: 1px solid #2a2a2e !important; }

.ring-wrap { display: flex; align-items: center; gap: 14px; margin-bottom: 6px; }
.ring { width: 76px; height: 76px; border-radius: 50%; display: flex; align-items: center;
  justify-content: center; flex-shrink: 0; }
.ring-inner { width: 60px; height: 60px; border-radius: 50%; background: #17171a;
  display: flex; align-items: center; justify-content: center; flex-direction: column; }
.ring-pct { font-size: 15px; font-weight: 700; line-height: 1; }
.ring-label { font-size: 8px; color: #9a9aa2; margin-top: 2px; }
.stat-line { font-size: 11px; color: #c8c8cc; margin: 2px 0; display: flex; justify-content: space-between; }
.stat-line span:last-child { color: #fff; font-weight: 600; }

.focus-badge { display: inline-block; font-size: 11px; padding: 4px 10px; border-radius: 8px;
  background: #3a2f66; color: #c9bdf7; margin-top: 4px; }
.style-badge { display: inline-block; font-size: 11px; padding: 4px 10px; border-radius: 8px;
  background: #1f3a5c; color: #8ab6f0; margin-top: 4px; }

.perf-row { margin-bottom: 8px; }
.perf-label { font-size: 11px; color: #c8c8cc; display: flex; justify-content: space-between; }
.perf-track { background: #2a2a2e; border-radius: 4px; height: 6px; margin-top: 3px; overflow: hidden; }
.perf-fill { background: #7c6df0; height: 100%; border-radius: 4px; }

.insight-card { background: #211d3a; border: 1px solid #3a2f66; border-radius: 10px;
  padding: 10px 12px; font-size: 12px; color: #d8d3f5; margin-top: 6px; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# --- One-time setup per server process ---
if "openrouter_configured" not in st.session_state:
    configure_openrouter()
    st.session_state.openrouter_configured = True

# --- Per-browser-session identity ---
if "user_id" not in st.session_state:
    st.session_state.user_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []
if "current_agent" not in st.session_state:
    st.session_state.current_agent = triage_agent
if "queued_message" not in st.session_state:
    st.session_state.queued_message = None

storage.current_user_id.set(st.session_state.user_id)
session = SQLiteSession(st.session_state.user_id, str(storage.STORAGE_ROOT / "conversations.db"))


def run_async(coro):
    return asyncio.run(coro)


def ring_html(pct: int) -> str:
    return (
        f'<div class="ring" style="background: conic-gradient(#7c6df0 {pct}%, #2a2a2e 0);">'
        f'<div class="ring-inner"><div class="ring-pct">{pct}%</div>'
        f'<div class="ring-label">Complete</div></div></div>'
    )


all_sessions = [storage.read_json(p, {}) for p in storage.all_interview_paths()]
in_progress = [s for s in all_sessions if s.get("status") in ("active", "paused")]
active_session = max(in_progress, key=lambda s: s.get("updated_at", ""), default=None)

initial = "👤"
if active_session:
    header_center = (
        f'<p class="header-breadcrumb">Active interview</p>'
        f'<span class="header-session">{active_session["role"]}</span>'
        f'<span class="track-badge">{active_session["track"].replace("_", " ").title()}</span>'
    )
else:
    header_center = '<p class="header-breadcrumb">No active interview yet</p>'

st.markdown(
    f'<div class="header-row">'
    f'<div><p class="header-title">Interview Prep Coach</p>'
    f'<p class="header-subtitle">Practice. Improve. Get hired.</p></div>'
    f'<div style="text-align:center;">{header_center}</div>'
    f'<div class="avatar-badge">{initial}</div>'
    f"</div>",
    unsafe_allow_html=True,
)

left_col, center_col, right_col = st.columns([1, 2.3, 1], gap="medium")

with left_col:
    st.markdown('<p class="section-label">Candidate materials</p>', unsafe_allow_html=True)

    st.caption("Resume (PDF)")
    resume_file = st.file_uploader("Resume", type="pdf", key="resume_upload", label_visibility="collapsed")
    if resume_file is not None and st.session_state.get("resume_upload_name") != resume_file.name:
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(resume_file.read())
            tmp_path = Path(tmp.name)
        run_async(parse_resume_file(tmp_path))
        tmp_path.unlink(missing_ok=True)
        st.session_state.resume_upload_name = resume_file.name
        st.success("Resume parsed.")

    st.caption("Job description (PDF)")
    jd_file = st.file_uploader("JD", type="pdf", key="jd_upload", label_visibility="collapsed")
    if jd_file is not None and st.session_state.get("jd_upload_name") != jd_file.name:
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(jd_file.read())
            tmp_path = Path(tmp.name)
        run_async(parse_job_description_file(tmp_path))
        tmp_path.unlink(missing_ok=True)
        st.session_state.jd_upload_name = jd_file.name
        st.success("Job description parsed.")

    st.markdown('<p class="section-label">Your sessions</p>', unsafe_allow_html=True)
    if not all_sessions:
        st.caption("No sessions yet - just start chatting.")
    else:
        status_class = {"active": "status-active", "paused": "status-paused", "completed": "status-completed"}
        status_label = {"active": "In progress", "paused": "Paused", "completed": "Completed"}
        for s in sorted(all_sessions, key=lambda x: x.get("updated_at", ""), reverse=True):
            is_active = active_session and s["session_id"] == active_session["session_id"]
            st.markdown(
                f'<div class="session-card{" active" if is_active else ""}">'
                f'<p class="session-card-title">{s["role"]}</p>'
                f'<p class="session-card-sub">{s["track"].replace("_", " ").title()}</p>'
                f'<span class="status-pill {status_class.get(s["status"], "")}">'
                f'{status_label.get(s["status"], s["status"])}</span></div>',
                unsafe_allow_html=True,
            )

    if st.button("Reset conversation"):
        st.session_state.messages = []
        st.session_state.current_agent = triage_agent
        session.clear_session()
        st.rerun()

with right_col:
    if active_session:
        stats = get_session_stats(active_session["session_id"])
        st.markdown('<p class="section-label">Session overview</p>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="ring-wrap">{ring_html(stats["percent_complete"])}'
            f'<div>'
            f'<div class="stat-line"><span>Round</span><span>{stats["current_round"]}/{stats["total_rounds"]}</span></div>'
            f'<div class="stat-line"><span>Questions</span><span>{stats["questions_answered"]}/{stats["total_rounds"]}</span></div>'
            f'<div class="stat-line"><span>Time spent</span><span>{stats["minutes_spent"]} min</span></div>'
            f"</div></div>",
            unsafe_allow_html=True,
        )

        st.markdown('<p class="section-label">Current focus</p>', unsafe_allow_html=True)
        st.markdown(f'<span class="focus-badge">{stats["current_focus"]}</span>', unsafe_allow_html=True)

        st.markdown('<p class="section-label">Interviewer style</p>', unsafe_allow_html=True)
        st.markdown('<span class="style-badge">Friendly &amp; supportive</span>', unsafe_allow_html=True)

        st.markdown('<p class="section-label">Your performance</p>', unsafe_allow_html=True)
        if any(v is not None for v in stats["performance"].values()):
            for label, value in stats["performance"].items():
                pct = (value / 10 * 100) if value is not None else 0
                display = f"{value}/10" if value is not None else "-"
                st.markdown(
                    f'<div class="perf-row"><div class="perf-label"><span>{label}</span>'
                    f'<span>{display}</span></div>'
                    f'<div class="perf-track"><div class="perf-fill" style="width:{pct}%;"></div></div></div>',
                    unsafe_allow_html=True,
                )
        else:
            st.caption("Answer a question to see your scores here.")

        if stats["recent_insight"]:
            st.markdown('<p class="section-label">Recent insight</p>', unsafe_allow_html=True)
            st.markdown(f'<div class="insight-card">{stats["recent_insight"]}</div>', unsafe_allow_html=True)
    else:
        st.caption("Start an interview to see session stats here.")

with center_col:
    chat_box = st.container(height=320, border=False, autoscroll=True)
    with chat_box:
        if not st.session_state.messages:
            with st.chat_message("assistant", avatar="🎯"):
                st.markdown(
                    "Hi! Upload your resume/a job description in the sidebar if you'd "
                    "like, then tell me what you want to practice - behavioral, "
                    "technical/coding, or system design."
                )
        for msg in st.session_state.messages:
            avatar = "🎯" if msg["role"] == "assistant" else "🙂"
            with st.chat_message(msg["role"], avatar=avatar):
                st.markdown(msg["content"])

    chip_cols = st.columns(4)
    chip_labels = ["Show my progress", "My weak areas", "Summary of last session", "Give me tips"]
    for col, label in zip(chip_cols, chip_labels):
        with col:
            if st.button(label, key=f"chip_{label}", use_container_width=True):
                st.session_state.queued_message = label

    user_input = st.chat_input("Type your message...")
    final_input = user_input or st.session_state.queued_message
    st.session_state.queued_message = None

    if final_input:
        st.session_state.messages.append({"role": "user", "content": final_input})
        with chat_box:
            with st.chat_message("user", avatar="🙂"):
                st.markdown(final_input)
            with st.chat_message("assistant", avatar="🎯"):
                with st.spinner("Thinking..."):
                    try:
                        result = run_async(
                            Runner.run(st.session_state.current_agent, final_input, session=session)
                        )
                        reply = result.final_output
                        st.session_state.current_agent = result.last_agent
                    except RuntimeError as e:
                        reply = f"Configuration error: {e}"
                st.markdown(reply)
        st.session_state.messages.append({"role": "assistant", "content": reply})
        st.rerun()