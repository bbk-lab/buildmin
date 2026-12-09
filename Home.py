import html
from datetime import date
import pandas as pd
import streamlit as st

st.set_page_config(page_title="BuildMinAI", page_icon="assets/favicon.png", layout="wide")

from core.auth import client, enabled, require_login
from core.registry import STAGES, STAGE_BY_KEY, TASKS, find, search
from core.ui import shell, status_line

user = require_login()
shell("Home.py", user=user, block=False)

# ---------- recent saved items (optional, needs your Supabase setup) ----------
saved = []
if enabled() and user and st.session_state.get("project_id"):
    try:
        saved = (client().table("saved_items").select("tool,title,updated_at").eq("project_id", st.session_state["project_id"])
                 .order("updated_at", desc=True).limit(6).execute().data or [])
    except Exception:
        saved = []
project = st.session_state.get("proj_sel") or "No project selected"

# ---------- hero ----------
with st.container(key="bm-hero"):
    st.markdown(f"<div class='bm-status'>{html.escape(project)} &nbsp;|&nbsp; {date.today():%A, %d %B %Y}</div>", unsafe_allow_html=True)
    st.markdown("# What are you working on today?")
    st.caption("Estimating, billing, site control, materials, QA/QC and design for civil engineers. Every calculation prints as an A4 report with signature blocks.")
    q = st.text_input("Find a tool", "", placeholder="Try: cube, bill, curve, cement, DXF", label_visibility="collapsed")
    st.markdown(f"<div class='bm-status'>{status_line()}</div>", unsafe_allow_html=True)

if q.strip():
    hits = search(q)
    if hits:
        cols = st.columns(3)
        for i, (stage, tool) in enumerate(hits):
            with cols[i % 3].container(key=f"bm-task-find-{i}"):
                st.page_link(tool.page, label=tool.name, icon=f":material/{tool.icon}:")
                st.caption(f"{stage.title}: {tool.desc}")
    else:
        st.info("No live tool matches that. Browse the stages below, or check the planned tools.")

# ---------- start with a task ----------
st.markdown("## Start with a task")
st.caption("The jobs site engineers and quantity surveyors do most often.")
live_tasks = [(label, find(name)) for label, name in TASKS if find(name)[1] and find(name)[1].live]
for row in range(0, len(live_tasks), 4):
    cols = st.columns(4)
    for i, (label, (stage, tool)) in enumerate(live_tasks[row:row + 4]):
        with cols[i].container(key=f"bm-task-{row + i}"):
            st.page_link(tool.page, label=label, icon=f":material/{tool.icon}:")
            st.caption(tool.name)

# ---------- the construction chain ----------
st.markdown("## The construction chain")
st.caption("From estimate to handover. Planned tools are shown so you can see what is coming.")
chain = [s for s in STAGES if s.key != "finance"]
for row in range(0, len(chain), 3):
    group = chain[row:row + 3]
    # equal card heights within a row
    need = max(4.6 + 2.55 * sum(t.live for t in s.tools) + 1.95 * sum(not t.live for t in s.tools) for s in group)
    st.markdown("<style>" + "".join(f".st-key-bm-stage-{s.key}{{min-height:{need:.1f}rem}}" for s in group) + "</style>", unsafe_allow_html=True)
    cols = st.columns(3)
    for i, stage in enumerate(chain[row:row + 3]):
        live = [t for t in stage.tools if t.live]
        soon = [t for t in stage.tools if not t.live]
        with cols[i].container(key=f"bm-stage-{stage.key}"):
            chip = f"<span class='bm-chip'>{len(live)} live</span>" if live else "<span class='bm-chip soon'>Planned</span>"
            st.markdown(f"<div class='bm-stage-h'><b>{html.escape(stage.title)}</b>{chip}</div><div class='bm-stage-p'>{html.escape(stage.blurb)}</div>", unsafe_allow_html=True)
            for t in live:
                st.page_link(t.page, label=t.name, icon=f":material/{t.icon}:")
            for t in soon:
                st.markdown(f"<div class='bm-soon-line'><span>{html.escape(t.name)}</span><span>Soon</span></div>", unsafe_allow_html=True)

# ---------- finance teaser ----------
fin = STAGE_BY_KEY["finance"]
with st.container(key="bm-finance"):
    st.markdown("### Financial manager is next")
    st.markdown("<p class='bm-fin-p'>Approved running bills and material ledgers will flow into project cashflow, subcontractor payments, retention and cost against budget.</p>"
                "<div class='bm-fin-tags'>" + "".join(f"<span>{html.escape(t.name)}</span>" for t in fin.tools) + "</div>", unsafe_allow_html=True)

# ---------- recent work ----------
if saved:
    st.markdown("## Recent work")
    d = pd.DataFrame(saved)
    d["updated_at"] = pd.to_datetime(d["updated_at"], errors="coerce").dt.strftime("%d %b %H:%M")
    st.dataframe(d.rename(columns={"tool": "Tool", "title": "Saved name", "updated_at": "Updated"}), hide_index=True, width="stretch")

st.caption("BuildMinAI | Construction Intelligence Platform. Calculators support, and do not replace, review by a licensed engineer.")