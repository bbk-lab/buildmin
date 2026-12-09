"""BuildMinAI design system: theme, sidebar navigation, project title block.

Every page needs only two lines (after st.set_page_config and require_login):

    from core.ui import shell
    shell(__file__)
"""
from __future__ import annotations

import html
from datetime import date
from pathlib import Path

from core.design_tokens import SVG_CLASSES_CSS, theme_block

import streamlit as st




def apply_theme():
    """Force Dark Mode globally across all BuildMinAI pages."""

    is_dark = True

    st.markdown(
        f"""
        <style>
        {theme_block(is_dark)}

        .stApp {{
            background-color: var(--bm-bg) !important;
            color: var(--bm-text) !important;
        }}

        [data-testid="stMain"] {{
            background-color: var(--bm-bg) !important;
            color: var(--bm-text) !important;
        }}

        [data-testid="stSidebar"] {{
            background-color: var(--bm-secondary) !important;
        }}

        [data-testid="stHeader"] {{
            background-color: var(--bm-bg) !important;
        }}

        .stApp p,
        .stApp label,
        .stApp span,
        .stApp h1,
        .stApp h2,
        .stApp h3,
        .stApp h4 {{
            color: var(--bm-text);
        }}

        .stApp input,
        .stApp textarea,
        .stApp [data-baseweb="select"] > div {{
            background-color: var(--bm-input) !important;
            color: var(--bm-text) !important;
            border-color: var(--bm-border) !important;
        }}
        </style>
        """,
        unsafe_allow_html=True
    )


from core.registry import STAGES, by_page, counts

ASSETS = Path(__file__).resolve().parent.parent / "assets"

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Alata&family=Instrument+Sans:wght@400;500;600;700&display=swap');

/* ---------- Global foundation ---------- */
html, body, [class*="css"], .stApp {
  font-family: var(--body);
  color: var(--bm-text);
}
.stApp {
  background: var(--bm-bg);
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
  color: var(--bm-text-heading) !important;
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
  color: var(--bm-text);
}
[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] * {
  color: var(--bm-muted) !important;
  opacity: 1 !important;
}
a {
  color: var(--bm-link);
}
*:focus-visible {
  outline: 2px solid var(--bm-button-bg) !important;
  outline-offset: 2px;
}
hr {
  border-color: var(--bm-border);
}

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] {
  background: var(--bm-sidebar-bg);
  border-right: 1px solid var(--bm-sidebar-border);
}
section[data-testid="stSidebar"] * {
  color: var(--bm-sidebar-text);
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
  color: var(--bm-sidebar-text) !important;
  font-size: .9rem;
}
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {
  background: var(--bm-sidebar-hover);
}
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] {
  background: linear-gradient(90deg, #0D9488, #2563EB) left / 3px 100% no-repeat, var(--bm-sidebar-hover);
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
  color: var(--bm-sidebar-text) !important;
  fill: var(--bm-sidebar-text) !important;
}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary {
  padding: .4rem .55rem;
  border-radius: 7px;
}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary:hover {
  background: var(--bm-sidebar-hover) !important;
}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary p {
  color: var(--bm-sidebar-text) !important;
  font-weight: 600;
  font-size: .92rem;
}
section[data-testid="stSidebar"] [data-testid="stExpanderDetails"] {
  padding: .1rem 0 .4rem .3rem;
}
section[data-testid="stSidebar"] hr {
  border-color: var(--bm-border-light);
  margin: .65rem 0;
}
.bm-soon-row {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  padding: .35rem .6rem;
  font-size: .86rem;
  color: var(--bm-muted) !important;
}
.bm-soon-row span:last-child {
  font-size: .75rem;
  border: 1px solid var(--bm-sidebar-border);
  border-radius: 99px;
  padding: 0 .5rem;
  color: var(--bm-sidebar-text) !important;
}
.bm-rail-note {
  font-size: .78rem;
  color: var(--bm-muted) !important;
  padding: .25rem .6rem;
}

/* ---------- Project information strip ---------- */
.bm-tb {
  display: grid;
  grid-template-columns: 2.2fr 1.6fr 1.4fr 1fr;
  background: var(--bm-card);
  border: 1px solid var(--bm-border-light);
  border-bottom: 3px solid var(--bm-sidebar-hover);
  border-radius: 8px;
  margin-bottom: 1.1rem;
  overflow: hidden;
  box-shadow: 0 2px 5px rgba(23, 43, 77, .05);
}
.bm-tb > div {
  padding: .6rem .85rem;
  border-right: 1px solid var(--bm-border-light);
  min-width: 0;
}
.bm-tb > div:last-child {
  border-right: 0;
}
.bm-tb .k {
  display: block;
  font-size: .72rem;
  font-weight: 600;
  color: var(--bm-muted) !important;
  line-height: 1.4;
  letter-spacing: .035em;
  opacity: 1 !important;
}
.bm-tb .v {
  display: block;
  font-weight: 700;
  font-size: .93rem;
  color: var(--bm-text-heading) !important;
  line-height: 1.5;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  opacity: 1 !important;
}

@media (max-width: 900px) {
  .bm-tb {
    grid-template-columns: 1fr 1fr;
  }
  .bm-tb > div {
    border-bottom: 1px solid var(--bm-border-light);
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
  background: var(--bm-button-bg) !important;
  border: 1px solid var(--bm-button-bg) !important;
  color: var(--bm-button-text) !important;
}
[data-testid="stBaseButton-primary"]:hover,
.stButton > button[kind="primary"]:hover {
  background: var(--bm-button-hover) !important;
  border-color: var(--bm-button-hover) !important;
  color: var(--bm-button-text) !important;
}
[data-testid="stBaseButton-secondary"],
.stDownloadButton > button {
  background: var(--bm-button-secondary-bg) !important;
  border: 1px solid var(--bm-button-secondary-border) !important;
  color: var(--bm-button-secondary-text) !important;
}
[data-testid="stBaseButton-secondary"]:hover,
.stDownloadButton > button:hover {
  background: var(--bm-button-secondary-bg) !important;
  border-color: var(--bm-link) !important;
  color: var(--bm-link) !important;
}
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-baseweb="select"] > div {
  border-radius: 7px;
}
[data-testid="stMetric"] {
  background: var(--bm-card);
  border: 1px solid var(--bm-border);
  border-radius: 9px;
  padding: .75rem .9rem;
}
[data-testid="stMetricLabel"] p {
  color: var(--bm-muted) !important;
  font-size: .82rem;
}
[data-testid="stMetricValue"] {
  color: var(--bm-text-heading) !important;
  font-variant-numeric: tabular-nums;
  font-weight: 700;
}
[data-baseweb="tab-list"] {
  gap: .4rem;
  border-bottom: 1px solid var(--bm-border);
}
[data-baseweb="tab-highlight"] {
  background: var(--bm-link);
}
[data-baseweb="tab"] p {
  color: var(--bm-text-heading) !important;
  font-weight: 600;
}
[data-testid="stAlert"] {
  border-radius: 8px;
}
[data-testid="stDataFrame"],
[data-testid="stDataEditor"] {
  border: 1px solid var(--bm-border);
  border-radius: 8px;
  overflow: hidden;
}
[data-testid="stExpander"] {
  background: var(--bm-card);
  border: 1px solid var(--bm-border);
  border-radius: 8px;
}
[data-testid="stFileUploader"] section {
  border-radius: 8px;
  border: 1.5px dashed var(--bm-muted);
  background: var(--bm-card);
}
hr {
  border-color: var(--bm-border);
}

/* ---------- File uploader visibility fix ---------- */
[data-testid="stFileUploader"] {
  background: var(--bm-card) !important;
  border: 1px solid var(--bm-border-light) !important;
  border-radius: 8px !important;
  padding: 8px !important;
}
[data-testid="stFileUploaderDropzone"] {
  background: var(--bm-card) !important;
  border: 1.5px dashed var(--bm-muted) !important;
  border-radius: 7px !important;
}
[data-testid="stFileUploaderDropzoneInstructions"],
[data-testid="stFileUploaderDropzoneInstructions"] p,
[data-testid="stFileUploaderDropzoneInstructions"] span,
[data-testid="stFileUploaderDropzoneInstructions"] small,
[data-testid="stFileUploaderDropzoneInstructions"] div {
  color: var(--bm-text) !important;
  opacity: 1 !important;
  visibility: visible !important;
}
[data-testid="stFileUploader"] small {
  color: var(--bm-muted) !important;
  opacity: 1 !important;
}
[data-testid="stFileUploaderDropzone"] button {
  background-color: var(--bm-link) !important;
  color: var(--bm-button-text) !important;
  border: 1px solid var(--bm-link) !important;
  border-radius: 6px !important;
  font-weight: 700 !important;
  opacity: 1 !important;
  visibility: visible !important;
  box-shadow: none !important;
}
[data-testid="stFileUploaderDropzone"] button *,
[data-testid="stFileUploaderDropzone"] button p,
[data-testid="stFileUploaderDropzone"] button span {
  color: var(--bm-button-text) !important;
  opacity: 1 !important;
}
[data-testid="stFileUploaderDropzone"] button:hover {
  background-color: var(--bm-button-hover) !important;
  border-color: var(--bm-button-hover) !important;
}
[data-testid="stFileUploaderFile"] {
  background: var(--bm-card) !important;
  border: 1px solid var(--bm-border-light) !important;
  border-radius: 6px !important;
}
[data-testid="stFileUploaderFile"] * {
  color: var(--bm-text) !important;
  opacity: 1 !important;
}
/* ---------- Home: hero panel ---------- */
.st-key-bm-hero {
  background: var(--bm-card);
  border: 1px solid var(--bm-border);
  border-radius: 10px;
  padding: 1.5rem 1.6rem 1.2rem;
  background-image:
    linear-gradient(rgba(19, 41, 75, .045) 1px, transparent 1px),
    linear-gradient(90deg, rgba(19, 41, 75, .045) 1px, transparent 1px);
  background-size: 28px 28px;
  margin-bottom: 1.4rem;
}
.st-key-bm-hero h1 {
  color: var(--bm-text-heading) !important;
  font-size: 2.3rem;
  max-width: 18ch;
}
.bm-status {
  color: var(--bm-muted) !important;
  font-size: .9rem;
  margin: .2rem 0;
}

/* ---------- Home: task cards ---------- */
[class*="st-key-bm-task-"] {
  min-height: 6.4rem;
  position: relative;
  background: var(--bm-card) !important;
  border: 1px solid var(--bm-border) !important;
  border-radius: 9px;
  padding: .85rem 1rem;
  opacity: 1 !important;
  filter: none !important;
}
[class*="st-key-bm-task-"]:hover {
  border-color: var(--bm-link) !important;
  box-shadow: 0 2px 9px rgba(37, 99, 235, .10);
}
[class*="st-key-bm-task-"] [data-testid="stPageLink-NavLink"],
[class*="st-key-bm-task-"] [data-testid="stPageLink-NavLink"] *,
[class*="st-key-bm-task-"] a,
[class*="st-key-bm-task-"] a *,
[class*="st-key-bm-task-"] [data-testid="stIconMaterial"] {
  color: var(--bm-text) !important;
  -webkit-text-fill-color: var(--bm-text) !important;
  opacity: 1 !important;
  filter: none !important;
}
[class*="st-key-bm-task-"] [data-testid="stPageLink-NavLink"] p {
  color: var(--bm-text) !important;
  -webkit-text-fill-color: var(--bm-text) !important;
  font-weight: 700 !important;
  font-size: 1rem;
  white-space: normal;
  overflow: visible;
  text-overflow: clip;
}
[class*="st-key-bm-task-"] [data-testid="stPageLink-NavLink"] svg,
[class*="st-key-bm-task-"] a svg {
  color: var(--bm-muted) !important;
  fill: var(--bm-muted) !important;
  opacity: 1 !important;
}
[class*="st-key-bm-task-"] [data-testid="stCaptionContainer"],
[class*="st-key-bm-task-"] [data-testid="stCaptionContainer"] * {
  color: var(--bm-muted) !important;
  -webkit-text-fill-color: var(--bm-muted) !important;
  opacity: 1 !important;
}
[class*="st-key-bm-task-"] [data-testid="stCaptionContainer"] {
  margin-top: -.2rem;
  padding-left: 1.9rem;
}

/* ---------- Home: construction-chain stage cards ---------- */
[class*="st-key-bm-stage-"] {
  background: var(--bm-card) !important;
  border: 1px solid var(--bm-border) !important;
  border-radius: 10px;
  padding: 1rem 1.1rem 1.1rem;
  opacity: 1 !important;
  filter: none !important;
}
[class*="st-key-bm-stage-"] h3,
[class*="st-key-bm-stage-"] .bm-stage-h,
[class*="st-key-bm-stage-"] .bm-stage-h b {
  color: var(--bm-text-heading) !important;
  -webkit-text-fill-color: var(--bm-text-heading) !important;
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
  color: var(--bm-muted) !important;
  -webkit-text-fill-color: var(--bm-muted) !important;
  opacity: 1 !important;
}
.bm-stage-p {
  font-size: .86rem;
  margin: .1rem 0 .5rem;
}
[class*="st-key-bm-stage-"] [data-testid="stPageLink-NavLink"],
[class*="st-key-bm-stage-"] [data-testid="stPageLink-NavLink"] *,
[class*="st-key-bm-stage-"] a,
[class*="st-key-bm-stage-"] a * {
  color: var(--bm-text-heading) !important;
  -webkit-text-fill-color: var(--bm-text-heading) !important;
  opacity: 1 !important;
  filter: none !important;
}
[class*="st-key-bm-stage-"] [data-testid="stPageLink-NavLink"] {
  padding: .3rem .4rem;
  border-radius: 6px;
}
[class*="st-key-bm-stage-"] [data-testid="stPageLink-NavLink"] p {
  color: var(--bm-text-heading) !important;
  -webkit-text-fill-color: var(--bm-text-heading) !important;
  font-size: .92rem;
  font-weight: 500 !important;
  white-space: normal;
  overflow: visible;
}
[class*="st-key-bm-stage-"] [data-testid="stPageLink-NavLink"] svg,
[class*="st-key-bm-stage-"] a svg {
  color: var(--bm-muted) !important;
  fill: var(--bm-muted) !important;
  opacity: 1 !important;
}
[class*="st-key-bm-stage-"] [data-testid="stPageLink-NavLink"]:hover {
  background: var(--bm-button-secondary-bg) !important;
}
.bm-chip {
  display: inline-block;
  font-size: .74rem;
  font-weight: 600;
  border-radius: 99px;
  padding: .12rem .6rem;
  background: var(--bm-success-bg);
  color: var(--bm-success-text) !important;
  white-space: nowrap;
}
.bm-chip.soon {
  background: var(--bm-warning-bg);
  color: var(--bm-warning-text) !important;
}
.bm-soon-line {
  display: flex;
  justify-content: space-between;
  color: var(--bm-muted) !important;
  font-size: .88rem;
  padding: .22rem .4rem;
}
.bm-soon-line span:last-child {
  font-size: .74rem;
}

/* ---------- Finance feature panel ---------- */
.st-key-bm-finance {
  background: var(--bm-sidebar-bg);
  border-radius: 10px;
  padding: 1.3rem 1.5rem 1.5rem;
}
.st-key-bm-finance,
.st-key-bm-finance * {
  color: var(--bm-sidebar-text);
}
.st-key-bm-finance h3 {
  color: var(--bm-text-inverse) !important;
  font-family: var(--display);
  font-weight: 600;
  font-size: 1.25rem;
  margin: 0 0 .2rem;
}
.st-key-bm-finance .bm-fin-p {
  color: var(--bm-muted) !important;
  max-width: 62ch;
  margin: 0 0 .6rem;
}
.bm-fin-tags {
  display: flex;
  gap: .5rem;
  flex-wrap: wrap;
}
.bm-fin-tags span {
  border: 1px solid var(--bm-sidebar-border);
  border-radius: 99px;
  padding: .15rem .7rem;
  font-size: .84rem;
  color: var(--bm-sidebar-text) !important;
}

/* ---------- Responsive and accessibility ---------- */
@media (max-width: 900px) {
  .block-container {
    padding-top: 3.6rem;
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
    st.markdown(f"<style>{CSS}{SVG_CLASSES_CSS}</style>", unsafe_allow_html=True)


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
                        st.markdown(f"<div class='bm-soon-row'><span>{html.escape(t.name)}</span><span>Soon</span></div>", unsafe_allow_html=True)
                elif soon:
                    st.markdown(f"<div class='bm-rail-note'>{len(soon)} more planned</div>", unsafe_allow_html=True)
        st.markdown("<hr/>", unsafe_allow_html=True)
        who = (user or {}).get("email") if isinstance(user, dict) else None
        st.markdown(f"<div class='bm-rail-note'>{html.escape(who or 'Local session')}</div>", unsafe_allow_html=True)


def title_block(group, tool, user=None):
    project = st.session_state.get("proj_sel") or "No project selected"
    who = (user or {}).get("email") if isinstance(user, dict) else None
    cells = [("Workspace", f"{group} / {tool}" if tool else group), ("Project", project), ("Signed in", who or "Local session"),
             ("Date", f"{date.today():%d %b %Y}")]
    inner = "".join(f"<div><span class='k'>{html.escape(k)}</span><span class='v' title='{html.escape(str(v))}'>{html.escape(str(v))}</span></div>" for k, v in cells)
    st.markdown(f"<div class='bm-tb'>{inner}</div>", unsafe_allow_html=True)


def shell(page_file=None, user=None, block=True):
    apply_theme()
    """Call once at the top of every page, right after set_page_config / require_login."""
    theme()
    stage, tool = by_page(page_file) if page_file else (None, None)
    sidebar(stage.key if stage else None, tool.name if tool else None, user)
    if block:
        title_block(stage.title if stage else "Home", tool.name if tool else None, user)


def status_line():
    live, soon = counts()
    return f"{live} tools live, {soon} planned, across {len(STAGES)} stages from estimate to finance."