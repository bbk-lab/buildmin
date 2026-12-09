"""BuildMinAI design system: theme, sidebar navigation, project title block.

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
:root{
  --navy-950:#172B4D;
  --navy-900:#1E3558;
  --navy-800:#29476F;

  --ink:#243B53;
  --muted:#64748B;

  --bg:#F3F7FC;
  --surface:#FFFFFF;
  --line:#E2E8F0;

  --amber:#2563EB;
  --amber-hover:#1D4ED8;
  --amber-soft:#EFF6FF;

  --ok:#15803D;
  --bad:#DC2626;
  --cyan:#0D9488;
  --magenta:#2563EB;

  --display:'Alata','Instrument Sans',system-ui,sans-serif;
  --body:'Instrument Sans',system-ui,-apple-system,'Segoe UI',sans-serif;
}
}
html,body,[class*="css"],.stApp{font-family:var(--body);color:var(--ink)}
.stApp{background:var(--bg)}
[data-testid="stHeader"]{background:transparent}
.block-container{max-width:1240px;padding-top:1.4rem;padding-bottom:4rem}
h1,h2,h3{font-family:var(--display);color:var(--ink);letter-spacing:-.01em;font-weight:400}
h1{font-size:2rem;line-height:1.15;margin-bottom:.15rem}
h2{font-size:1.35rem;margin-top:.4rem}
h3{font-size:1.1rem}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] *{color:var(--muted)!important;opacity:1!important}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] *{color:#97ACD5!important}
img[data-testid="stSidebarLogo"],img.stLogo{height:3.4rem!important;width:auto!important;max-width:none!important}
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"]{height:auto;padding:1.2rem 1rem .8rem}
a{color:var(--amber)}
*:focus-visible{outline:2px solid var(--cyan)!important;outline-offset:2px}

/* ---------- sidebar rail ---------- */
section[data-testid="stSidebar"]{background:var(--navy-900);border-right:1px solid #0A1830}
section[data-testid="stSidebar"] *{color:#E8EEF8}
[data-testid="stSidebarNav"]{display:none}
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"]{padding:1.1rem 1rem .6rem}
section[data-testid="stSidebar"] .block-container,section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{padding-top:.4rem}
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]{border-radius:6px;padding:.38rem .6rem;min-height:0}
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p{font-size:.9rem}
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover{background:var(--navy-800)}
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"]{
  background:linear-gradient(var(--cyan),var(--magenta)) left/3px 100% no-repeat,var(--navy-800);font-weight:600}
section[data-testid="stSidebar"] [data-testid="stExpander"],section[data-testid="stSidebar"] [data-testid="stExpander"] details{border:0!important;background:transparent!important}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary,section[data-testid="stSidebar"] [data-testid="stExpander"] details[open]>summary{background:transparent!important}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary *,section[data-testid="stSidebar"] [data-testid="stExpander"] summary svg{color:#E8EEF8!important;fill:#E8EEF8!important}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary{padding:.35rem .5rem;border-radius:6px}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary:hover{background:var(--navy-800)!important}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary p{font-weight:600;font-size:.92rem;color:#E8EEF8}
section[data-testid="stSidebar"] [data-testid="stExpanderDetails"]{padding:.1rem 0 .4rem .3rem}
section[data-testid="stSidebar"] hr{border-color:#27406B;margin:.6rem 0}
.bm-soon-row{display:flex;justify-content:space-between;gap:8px;padding:.3rem .6rem;font-size:.86rem;color:#97ACD5!important}
.bm-soon-row span:last-child{font-size:.75rem;border:1px solid #3A5688;border-radius:99px;padding:0 .5rem;color:#97ACD5!important}
.bm-rail-note{font-size:.78rem;color:#97ACD5!important;padding:.2rem .6rem}

/* ---------- project title block (drawing-sheet strip) ---------- */

/* ---------- Professional project information bar ---------- */
.bm-tb {
    display: grid;
    grid-template-columns: 2.2fr 1.6fr 1.4fr 1fr;

    background: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-bottom: 3px solid #29476F;
    border-radius: 8px;

    margin-bottom: 1.1rem;
    overflow: hidden;
    box-shadow: 0 2px 5px rgba(23, 43, 77, 0.06);
}

.bm-tb > div {
    padding: .65rem .85rem;
    border-right: 1px solid #D5DEE9;
    min-width: 0;
}

.bm-tb > div:last-child {
    border-right: 0;
}

/* Information labels */
.bm-tb .k {
    display: block;
    font-size: .74rem;
    font-weight: 600;
    color: #526579 !important;
    line-height: 1.4;
    letter-spacing: .035em;
    opacity: 1 !important;
}

/* Information values */
.bm-tb .v {
    display: block;
    font-weight: 700;
    font-size: .95rem;
    color: #172B4D !important;
    line-height: 1.5;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    opacity: 1 !important;
}

@media(max-width:900px) {
    .bm-tb {
        grid-template-columns: 1fr 1fr;
    }

    .bm-tb > div {
        border-bottom: 1px solid #D5DEE9;
    }
}

/* ---------- controls ---------- */
.stButton>button,.stDownloadButton>button,[data-testid="stBaseButton-secondary"],[data-testid="stBaseButton-primary"]{
  border-radius:6px;font-weight:600;font-family:var(--body);border:1px solid var(--line)}
[data-testid="stBaseButton-primary"],.stButton>button[kind="primary"]{background:var(--amber);border-color:var(--amber);color:#fff}
[data-testid="stBaseButton-primary"]:hover,.stButton>button[kind="primary"]:hover{background:var(--amber-hover);border-color:var(--amber-hover);color:#fff}
[data-testid="stBaseButton-secondary"]:hover,.stDownloadButton>button:hover{border-color:var(--amber);color:var(--amber)}
[data-testid="stTextInput"] input,[data-testid="stNumberInput"] input,[data-baseweb="select"]>div{border-radius:6px}
[data-testid="stMetric"]{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:.7rem .9rem}
[data-testid="stMetricLabel"] p{color:var(--muted);font-size:.82rem}
[data-testid="stMetricValue"]{font-variant-numeric:tabular-nums;font-weight:600}
[data-baseweb="tab-list"]{gap:.4rem;border-bottom:1px solid var(--line)}
[data-baseweb="tab-highlight"]{background:var(--amber)}
[data-baseweb="tab"] p{font-weight:600}
[data-testid="stAlert"]{border-radius:8px}
[data-testid="stDataFrame"],[data-testid="stDataEditor"]{border:1px solid var(--line);border-radius:8px;overflow:hidden}
[data-testid="stExpander"]{background:var(--surface);border:1px solid var(--line);border-radius:8px}
[data-testid="stFileUploader"] section{border-radius:8px;border:1.5px dashed #9FB0CB;background:var(--surface)}
hr{border-color:var(--line)}



/* ---------- BuildMinAI: File uploader visibility fix ---------- */

/* Main uploader container */
[data-testid="stFileUploader"] {
    background: #FFFFFF !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 8px !important;
    padding: 8px !important;
}

/* Dropzone */
[data-testid="stFileUploaderDropzone"] {
    background: #F8FAFC !important;
    border: 1.5px dashed #94A3B8 !important;
    border-radius: 7px !important;
}

/* Upload instructions */
[data-testid="stFileUploaderDropzoneInstructions"],
[data-testid="stFileUploaderDropzoneInstructions"] p,
[data-testid="stFileUploaderDropzoneInstructions"] span,
[data-testid="stFileUploaderDropzoneInstructions"] small,
[data-testid="stFileUploaderDropzoneInstructions"] div {
    color: #334155 !important;
    opacity: 1 !important;
    visibility: visible !important;
}

/* File size and supported formats */
[data-testid="stFileUploader"] small {
    color: #475569 !important;
    opacity: 1 !important;
}

/* Browse Files button - independent styling */
[data-testid="stFileUploaderDropzone"] button {
    background-color: #2563EB !important;
    color: #FFFFFF !important;
    border: 1px solid #2563EB !important;
    border-radius: 6px !important;
    font-weight: 700 !important;
    opacity: 1 !important;
    visibility: visible !important;
    box-shadow: none !important;
}

/* Button text */
[data-testid="stFileUploaderDropzone"] button p,
[data-testid="stFileUploaderDropzone"] button span {
    color: #FFFFFF !important;
    opacity: 1 !important;
}

/* Button hover */
[data-testid="stFileUploaderDropzone"] button:hover {
    background-color: #1D4ED8 !important;
    border-color: #1D4ED8 !important;
    color: #FFFFFF !important;
}

/* Uploaded file information */
[data-testid="stFileUploaderFile"] {
    background: #F8FAFC !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 6px !important;
}

[data-testid="stFileUploaderFile"] * {
    color: #243B53 !important;
    opacity: 1 !important;
}



/* ---------- home: hero, task cards, stage cards ---------- */
.st-key-bm-hero{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:1.5rem 1.6rem 1.2rem;
  background-image:linear-gradient(rgba(19,41,75,.045) 1px,transparent 1px),linear-gradient(90deg,rgba(19,41,75,.045) 1px,transparent 1px);
  background-size:28px 28px;margin-bottom:1.4rem}
.st-key-bm-hero h1{font-size:2.3rem;max-width:18ch}
.bm-status{color:var(--muted);font-size:.9rem;margin:.2rem 0 .2rem}
[class*="st-key-bm-task-"]{min-height:6.4rem;position:relative;background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:.85rem 1rem}
[class*="st-key-bm-task-"]:hover{border-color:var(--amber);box-shadow:0 0 0 1px var(--amber) inset}
[class*="st-key-bm-task-"] a::after{content:"";position:absolute;inset:0}
[class*="st-key-bm-task-"] [data-testid="stPageLink-NavLink"]{padding:0;background:transparent}
[class*="st-key-bm-task-"] [data-testid="stPageLink-NavLink"] p{font-weight:600;font-size:1rem;white-space:normal;overflow:visible;text-overflow:clip}
[class*="st-key-bm-task-"] [data-testid="stCaptionContainer"]{margin-top:-.2rem;padding-left:1.9rem}
[class*="st-key-bm-stage-"]{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:1rem 1.1rem 1.1rem}
.bm-stage-h{display:flex;justify-content:space-between;align-items:baseline;gap:.6rem}
.bm-stage-h b{font-family:var(--display);font-weight:400;font-size:1.12rem}
.bm-chip{font-size:.74rem;border-radius:99px;padding:.05rem .55rem;background:#E6F4EA;color:#14532D;white-space:nowrap}
.bm-chip.soon{background:var(--amber-soft);color:#7C3A06}
.bm-stage-p{color:var(--muted);font-size:.86rem;margin:.1rem 0 .5rem}
[class*="st-key-bm-stage-"] [data-testid="stPageLink-NavLink"]{padding:.28rem .4rem;border-radius:6px}
[class*="st-key-bm-stage-"] [data-testid="stPageLink-NavLink"]:hover{background:var(--amber-soft)}
[class*="st-key-bm-stage-"] [data-testid="stPageLink-NavLink"] p{font-size:.92rem;white-space:normal;overflow:visible}
[class*="st-key-bm-stage-"] h3,[class*="st-key-bm-stage-"] .bm-stage-h b{font-family:var(--display)}
.bm-soon-line{display:flex;justify-content:space-between;color:var(--muted);font-size:.88rem;padding:.22rem .4rem}
.bm-soon-line span:last-child{font-size:.74rem}
.st-key-bm-finance{background:var(--navy-900);border-radius:10px;padding:1.3rem 1.5rem 1.5rem}
.st-key-bm-finance *{color:#E8EEF8}
.st-key-bm-finance h3{font-family:var(--display);font-weight:400;font-size:1.25rem;margin:0 0 .2rem}
.st-key-bm-finance .bm-fin-p{color:#B9C8E4!important;max-width:62ch;margin:0 0 .6rem}
.bm-fin-tags{display:flex;gap:.5rem;flex-wrap:wrap}
.bm-fin-tags span{border:1px solid #3A5688;border-radius:99px;padding:.15rem .7rem;font-size:.84rem}

@media(max-width:900px){.block-container{padding-top:3.6rem}}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}

/* ---------- heading visibility fix ---------- */

.stApp h1,
.stApp h2,
.stApp h3,
.stApp h4,
.stApp [data-testid="stMarkdownContainer"] h1,
.stApp [data-testid="stMarkdownContainer"] h2,
.stApp [data-testid="stMarkdownContainer"] h3 {
    color: #1E3558 !important;
    opacity: 1 !important;
    font-weight: 600 !important;
}

/* Main page headings */
.stApp h1 {
    color: #172B4D !important;
}

/* Section headings */
.stApp h2,
.stApp h3 {
    color: #29476F !important;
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
    """Call once at the top of every page, right after set_page_config / require_login."""
    theme()
    stage, tool = by_page(page_file) if page_file else (None, None)
    sidebar(stage.key if stage else None, tool.name if tool else None, user)
    if block:
        title_block(stage.title if stage else "Home", tool.name if tool else None, user)


def status_line():
    live, soon = counts()
    return f"{live} tools live, {soon} planned, across {len(STAGES)} stages from estimate to finance."