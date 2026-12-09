"""BuildMinAI design system: theme, sidebar navigation, and project title block.

Every page needs only two lines (after st.set_page_config and require_login):

    from core.ui import shell
    shell(__file__)
"""
from __future__ import annotations

import html
from datetime import date
from pathlib import Path

import streamlit as st

from core.registry import STAGES, by_page, counts

ASSETS = Path(__file__).resolve().parent.parent / "assets"

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Alata&family=Instrument+Sans:wght@400;500;600;700&display=swap');

:root {
  --navy-950: #172B4D;
  --navy-900: #1E3558;
  --navy-800: #29476F;
  --ink: #243B53;
  --muted: #526579;
  --bg: #F3F7FC;
  --surface: #FFFFFF;
  --line: #D7E0EA;
  --blue: #2563EB;
  --blue-hover: #1D4ED8;
  --blue-soft: #EFF6FF;
  --ok: #15803D;
  --warning: #B45309;
  --bad: #DC2626;
  --cyan: #0D9488;
  --display: 'Alata', 'Instrument Sans', system-ui, sans-serif;
  --body: 'Instrument Sans', system-ui, -apple-system, 'Segoe UI', sans-serif;
}

/* ---------- Global foundation ---------- */
html, body, [class*="css"], .stApp {
  font-family: var(--body);
  color: var(--ink);
}
.stApp {
  background: var(--bg);
}
[data-testid="stHeader"] {
  background: transparent;
}
.block-container {
  max-width: 1320px;
  padding-top: 1.5rem;
  padding-bottom: 4rem;
}
.stApp h1, .stApp h2, .stApp h3, .stApp h4 {
  color: var(--navy-950) !important;
  opacity: 1 !important;
  font-family: var(--display);
  letter-spacing: -.01em;
  font-weight: 600;
}
.stApp h1 {
  font-size: 2.1rem;
  line-height: 1.18;
  margin-bottom: .25rem;
}
.stApp h2 {
  font-size: 1.55rem;
  margin-top: .5rem;
}
.stApp h3 {
  font-size: 1.15rem;
}
.stApp p {
  color: var(--ink);
}
[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] * {
  color: var(--muted) !important;
  opacity: 1 !important;
}
a {
  color: var(--blue);
}
*:focus-visible {
  outline: 2px solid var(--cyan) !important;
  outline-offset: 2px;
}
hr {
  border-color: var(--line);
}

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] {
  background: var(--navy-900);
  border-right: 1px solid #142844;
}
section[data-testid="stSidebar"] * {
  color: #E8EEF8;
}
[data-testid="stSidebarNav"] {
  display: none;
}
img[data-testid="stSidebarLogo"], img.stLogo {
  height: 3.4rem !important;
  width: auto !important;
  max-width: none !important;
}
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] {
  height: auto;
  padding: 1.1rem 1rem .7rem;
}
section[data-testid="stSidebar"] .block-container,
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
  padding-top: .4rem;
}
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {
  border-radius: 7px;
  padding: .4rem .6rem;
  min-height: 0;
}
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p {
  color: #E8EEF8 !important;
  font-size: .9rem;
}
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {
  background: var(--navy-800);
}
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] {
  background: linear-gradient(var(--cyan), var(--blue)) left / 3px 100% no-repeat, var(--navy-800);
  font-weight: 600;
}
section[data-testid="stSidebar"] [data-testid="stExpander"],
section[data-testid="stSidebar"] [data-testid="stExpander"] details {
  border: 0 !important;
  background: transparent !important;
}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary,
section[data-testid="stSidebar"] [data-testid="stExpander"] details[open] > summary {
  background: transparent !important;
}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary *,
section[data-testid="stSidebar"] [data-testid="stExpander"] summary svg {
  color: #E8EEF8 !important;
  fill: #E8EEF8 !important;
}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary {
  padding: .4rem .55rem;
  border-radius: 7px;
}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary:hover {
  background: var(--navy-800) !important;
}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary p {
  color: #E8EEF8 !important;
  font-weight: 600;
  font-size: .92rem;
}
section[data-testid="stSidebar"] [data-testid="stExpanderDetails"] {
  padding: .1rem 0 .4rem .3rem;
}
section[data-testid="stSidebar"] hr {
  border-color: #385174;
  margin: .65rem 0;
}
.bm-soon-row {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  padding: .35rem .6rem;
  font-size: .86rem;
  color: #C4D2E5 !important;
}
.bm-soon-row span:last-child {
  font-size: .75rem;
  border: 1px solid #587092;
  border-radius: 99px;
  padding: 0 .5rem;
  color: #D8E3F1 !important;
}
.bm-rail-note {
  font-size: .78rem;
  color: #C4D2E5 !important;
  padding: .25rem .6rem;
}

/* ---------- Project information strip ---------- */
.bm-tb {
  display: grid;
  grid-template-columns: 2.2fr 1.6fr 1.4fr 1fr;
  background: #F8FAFC;
  border: 1px solid #CBD5E1;
  border-bottom: 3px solid var(--navy-800);
  border-radius: 8px;
  margin-bottom: 1.1rem;
  overflow: hidden;
  box-shadow: 0 2px 5px rgba(23, 43, 77, .05);
}
.bm-tb > div {
  padding: .6rem .85rem;
  border-right: 1px solid #D7E0EA;
  min-width: 0;
}
.bm-tb > div:last-child {
  border-right: 0;
}
.bm-tb .k {
  display: block;
  font-size: .72rem;
  font-weight: 600;
  color: #526579 !important;
  line-height: 1.4;
  letter-spacing: .035em;
  opacity: 1 !important;
}
.bm-tb .v {
  display: block;
  font-weight: 700;
  font-size: .93rem;
  color: #172B4D !important;
  line-height: 1.5;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  opacity: 1 !important;
}

/* ---------- Buttons and form controls ---------- */
.stButton > button,
.stDownloadButton > button,
[data-testid="stBaseButton-secondary"],
[data-testid="stBaseButton-primary"] {
  border-radius: 7px;
  font-weight: 600;
  font-family: var(--body);
}
[data-testid="stBaseButton-primary"],
.stButton > button[kind="primary"] {
  background: var(--blue) !important;
  border: 1px solid var(--blue) !important;
  color: #FFFFFF !important;
}
[data-testid="stBaseButton-primary"]:hover,
.stButton > button[kind="primary"]:hover {
  background: var(--blue-hover) !important;
  border-color: var(--blue-hover) !important;
  color: #FFFFFF !important;
}
[data-testid="stBaseButton-secondary"],
.stDownloadButton > button {
  background: #FFFFFF !important;
  border: 1px solid #CBD5E1 !important;
  color: #29476F !important;
}
[data-testid="stBaseButton-secondary"]:hover,
.stDownloadButton > button:hover {
  background: #EFF6FF !important;
  border-color: var(--blue) !important;
  color: #1D4ED8 !important;
}
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-baseweb="select"] > div {
  border-radius: 7px;
}
[data-testid="stMetric"] {
  background: #FFFFFF;
  border: 1px solid var(--line);
  border-radius: 9px;
  padding: .75rem .9rem;
}
[data-testid="stMetricLabel"] p {
  color: var(--muted) !important;
  font-size: .82rem;
}
[data-testid="stMetricValue"] {
  color: var(--navy-950) !important;
  font-variant-numeric: tabular-nums;
  font-weight: 700;
}
[data-baseweb="tab-list"] {
  gap: .4rem;
  border-bottom: 1px solid var(--line);
}
[data-baseweb="tab-highlight"] {
  background: var(--blue);
}
[data-baseweb="tab"] p {
  color: #29476F !important;
  font-weight: 600;
}
[data-testid="stAlert"] {
  border-radius: 8px;
}
[data-testid="stDataFrame"],
[data-testid="stDataEditor"] {
  border: 1px solid var(--line);
  border-radius: 8px;
  overflow: hidden;
}
[data-testid="stExpander"] {
  background: #FFFFFF;
  border: 1px solid var(--line);
  border-radius: 8px;
}

/* ---------- File uploader ---------- */
[data-testid="stFileUploader"] {
  background: #FFFFFF !important;
  border: 1px solid #CBD5E1 !important;
  border-radius: 9px !important;
  padding: 8px !important;
}
[data-testid="stFileUploaderDropzone"] {
  background: #F8FAFC !important;
  border: 1.5px dashed #94A3B8 !important;
  border-radius: 7px !important;
}
[data-testid="stFileUploaderDropzoneInstructions"],
[data-testid="stFileUploaderDropzoneInstructions"] p,
[data-testid="stFileUploaderDropzoneInstructions"] span,
[data-testid="stFileUploaderDropzoneInstructions"] small {
  color: #334155 !important;
  opacity: 1 !important;
  -webkit-text-fill-color: #334155 !important;
}
[data-testid="stFileUploader"] small {
  color: #475569 !important;
  opacity: 1 !important;
}
[data-testid="stFileUploaderDropzone"] button {
  background: #2563EB !important;
  color: #FFFFFF !important;
  border: 1px solid #2563EB !important;
  border-radius: 6px !important;
  font-weight: 700 !important;
  opacity: 1 !important;
  box-shadow: none !important;
}
[data-testid="stFileUploaderDropzone"] button *,
[data-testid="stFileUploaderDropzone"] button p,
[data-testid="stFileUploaderDropzone"] button span {
  color: #FFFFFF !important;
  -webkit-text-fill-color: #FFFFFF !important;
  opacity: 1 !important;
}
[data-testid="stFileUploaderDropzone"] button:hover {
  background: #1D4ED8 !important;
  border-color: #1D4ED8 !important;
}
[data-testid="stFileUploaderFile"] {
  background: #F8FAFC !important;
  border: 1px solid #CBD5E1 !important;
  border-radius: 6px !important;
}
[data-testid="stFileUploaderFile"] * {
  color: #243B53 !important;
  opacity: 1 !important;
}

/* ---------- Home: hero panel ---------- */
.st-key-bm-hero {
  background: #FFFFFF;
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 1.5rem 1.6rem 1.2rem;
  background-image:
    linear-gradient(rgba(19, 41, 75, .045) 1px, transparent 1px),
    linear-gradient(90deg, rgba(19, 41, 75, .045) 1px, transparent 1px);
  background-size: 28px 28px;
  margin-bottom: 1.4rem;
}
.st-key-bm-hero h1 {
  color: #172B4D !important;
  font-size: 2.3rem;
  max-width: 18ch;
}
.bm-status {
  color: #526579 !important;
  font-size: .9rem;
  margin: .2rem 0;
}

/* ---------- Home: task cards ---------- */
[class*="st-key-bm-task-"] {
  min-height: 6.4rem;
  position: relative;
  background: #FFFFFF !important;
  border: 1px solid #D7E0EA !important;
  border-radius: 9px;
  padding: .85rem 1rem;
  opacity: 1 !important;
  filter: none !important;
}
[class*="st-key-bm-task-"]:hover {
  border-color: #2563EB !important;
  box-shadow: 0 2px 9px rgba(37, 99, 235, .10);
}

/* Streamlit page-link anchor and all nested text/icon nodes.
   The explicit text fill and opacity prevent pale inherited styles. */
[class*="st-key-bm-task-"] [data-testid="stPageLink-NavLink"],
[class*="st-key-bm-task-"] [data-testid="stPageLink-NavLink"] *,
[class*="st-key-bm-task-"] a,
[class*="st-key-bm-task-"] a *,
[class*="st-key-bm-task-"] [data-testid="stIconMaterial"] {
  color: #243B53 !important;
  -webkit-text-fill-color: #243B53 !important;
  opacity: 1 !important;
  filter: none !important;
}
[class*="st-key-bm-task-"] [data-testid="stPageLink-NavLink"] p {
  color: #243B53 !important;
  -webkit-text-fill-color: #243B53 !important;
  font-weight: 700 !important;
  font-size: 1rem;
  white-space: normal;
  overflow: visible;
  text-overflow: clip;
}
[class*="st-key-bm-task-"] [data-testid="stPageLink-NavLink"] svg,
[class*="st-key-bm-task-"] a svg {
  color: #526579 !important;
  fill: #526579 !important;
  opacity: 1 !important;
}
[class*="st-key-bm-task-"] [data-testid="stCaptionContainer"],
[class*="st-key-bm-task-"] [data-testid="stCaptionContainer"] * {
  color: #526579 !important;
  -webkit-text-fill-color: #526579 !important;
  opacity: 1 !important;
}
[class*="st-key-bm-task-"] [data-testid="stCaptionContainer"] {
  margin-top: -.2rem;
  padding-left: 1.9rem;
}

/* ---------- Home: construction-chain stage cards ---------- */
[class*="st-key-bm-stage-"] {
  background: #FFFFFF !important;
  border: 1px solid #D7E0EA !important;
  border-radius: 10px;
  padding: 1rem 1.1rem 1.1rem;
  opacity: 1 !important;
  filter: none !important;
}
[class*="st-key-bm-stage-"] h3,
[class*="st-key-bm-stage-"] .bm-stage-h,
[class*="st-key-bm-stage-"] .bm-stage-h b {
  color: #172B4D !important;
  -webkit-text-fill-color: #172B4D !important;
  font-family: var(--display);
  font-weight: 600 !important;
  opacity: 1 !important;
}
.bm-stage-h {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: .6rem;
}
.bm-stage-h b {
  font-size: 1.12rem;
}
[class*="st-key-bm-stage-"] .bm-stage-p,
[class*="st-key-bm-stage-"] .bm-stage-p *,
[class*="st-key-bm-stage-"] p {
  color: #526579 !important;
  -webkit-text-fill-color: #526579 !important;
  opacity: 1 !important;
}
.bm-stage-p {
  font-size: .86rem;
  margin: .1rem 0 .5rem;
}

/* Stage navigation links: explicitly dark text, not inherited pale text */
[class*="st-key-bm-stage-"] [data-testid="stPageLink-NavLink"],
[class*="st-key-bm-stage-"] [data-testid="stPageLink-NavLink"] *,
[class*="st-key-bm-stage-"] a,
[class*="st-key-bm-stage-"] a * {
  color: #29476F !important;
  -webkit-text-fill-color: #29476F !important;
  opacity: 1 !important;
  filter: none !important;
}
[class*="st-key-bm-stage-"] [data-testid="stPageLink-NavLink"] {
  padding: .3rem .4rem;
  border-radius: 6px;
}
[class*="st-key-bm-stage-"] [data-testid="stPageLink-NavLink"] p {
  color: #29476F !important;
  -webkit-text-fill-color: #29476F !important;
  font-size: .92rem;
  font-weight: 500 !important;
  white-space: normal;
  overflow: visible;
}
[class*="st-key-bm-stage-"] [data-testid="stPageLink-NavLink"] svg,
[class*="st-key-bm-stage-"] a svg {
  color: #64748B !important;
  fill: #64748B !important;
  opacity: 1 !important;
}
[class*="st-key-bm-stage-"] [data-testid="stPageLink-NavLink"]:hover {
  background: #EFF6FF !important;
}
.bm-chip {
  display: inline-block;
  font-size: .74rem;
  font-weight: 600;
  border-radius: 99px;
  padding: .12rem .6rem;
  background: #DCFCE7;
  color: #166534 !important;
  white-space: nowrap;
}
.bm-chip.soon {
  background: #FEF3C7;
  color: #92400E !important;
}
.bm-soon-line {
  display: flex;
  justify-content: space-between;
  color: #526579 !important;
  font-size: .88rem;
  padding: .22rem .4rem;
}
.bm-soon-line span:last-child {
  font-size: .74rem;
}

/* ---------- Finance feature panel ---------- */
.st-key-bm-finance {
  background: var(--navy-900);
  border-radius: 10px;
  padding: 1.3rem 1.5rem 1.5rem;
}
.st-key-bm-finance,
.st-key-bm-finance * {
  color: #E8EEF8;
}
.st-key-bm-finance h3 {
  color: #FFFFFF !important;
  font-family: var(--display);
  font-weight: 600;
  font-size: 1.25rem;
  margin: 0 0 .2rem;
}
.st-key-bm-finance .bm-fin-p {
  color: #D1DDED !important;
  max-width: 62ch;
  margin: 0 0 .6rem;
}
.bm-fin-tags {
  display: flex;
  gap: .5rem;
  flex-wrap: wrap;
}
.bm-fin-tags span {
  border: 1px solid #587092;
  border-radius: 99px;
  padding: .15rem .7rem;
  font-size: .84rem;
  color: #E8EEF8 !important;
}

/* ---------- Responsive and accessibility ---------- */
@media (max-width: 900px) {
  .block-container {
    padding-top: 3.6rem;
  }
  .bm-tb {
    grid-template-columns: 1fr 1fr;
  }
  .bm-tb > div {
    border-bottom: 1px solid var(--line);
  }
}
@media (max-width: 560px) {
  .bm-tb {
    grid-template-columns: 1fr;
  }
  .bm-tb > div {
    border-right: 0;
  }
}
@media (prefers-reduced-motion: reduce) {
  * {
    transition: none !important;
    animation: none !important;
  }
}
"""


def theme():
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def _logo():
    full, mark = ASSETS / "logo.png", ASSETS / "logo_mark.png"
    if full.exists():
        try:
            st.logo(str(full), icon_image=str(mark) if mark.exists() else None, size="large")
        except TypeError:  # older Streamlit without size / link
            st.logo(str(full))


def sidebar(current_stage_key=None, current_tool_name=None, user=None):
    _logo()
    with st.sidebar:
        st.page_link("Home.py", label="Home", icon=":material/home:")
        st.markdown("<hr/>", unsafe_allow_html=True)
        for s in STAGES:
            live = [t for t in s.tools if t.live]
            soon = [t for t in s.tools if not t.live]
            if not live and s.key != "finance":
                continue
            with st.expander(s.title, expanded=(s.key == current_stage_key)):
                for t in live:
                    st.page_link(t.page, label=t.name, icon=f":material/{t.icon}:")
                if s.key == "finance":
                    for t in soon:
                        st.markdown(
                            f"<div class='bm-soon-row'><span>{html.escape(t.name)}</span>"
                            f"<span>Soon</span></div>",
                            unsafe_allow_html=True,
                        )
                elif soon:
                    st.markdown(
                        f"<div class='bm-rail-note'>{len(soon)} more planned</div>",
                        unsafe_allow_html=True,
                    )
        st.markdown("<hr/>", unsafe_allow_html=True)
        who = (user or {}).get("email") if isinstance(user, dict) else None
        st.markdown(
            f"<div class='bm-rail-note'>{html.escape(who or 'Local session')}</div>",
            unsafe_allow_html=True,
        )


def title_block(group, tool, user=None):
    project = st.session_state.get("proj_sel") or "No project selected"
    who = (user or {}).get("email") if isinstance(user, dict) else None
    cells = [
        ("Workspace", f"{group} / {tool}" if tool else group),
        ("Project", project),
        ("Signed in", who or "Local session"),
        ("Date", f"{date.today():%d %b %Y}"),
    ]
    inner = "".join(
        f"<div><span class='k'>{html.escape(k)}</span>"
        f"<span class='v' title='{html.escape(str(v))}'>{html.escape(str(v))}</span></div>"
        for k, v in cells
    )
    st.markdown(f"<div class='bm-tb'>{inner}</div>", unsafe_allow_html=True)


def shell(page_file=None, user=None, block=True):
    """Call once at the top of every page, right after set_page_config / require_login."""
    theme()
    stage, tool = by_page(page_file) if page_file else (None, None)
    sidebar(stage.key if stage else None, tool.name if tool else None, user)
    if block:
        title_block(stage.title if stage else "Home", tool.name if tool else None, user)


def status_line():
    live, soon = counts()
    return f"{live} tools live, {soon} planned, across {len(STAGES)} stages from estimate to finance."
