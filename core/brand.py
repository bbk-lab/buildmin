"""Brand assets, workspace polish CSS, and the printable report shell shared by all report pages."""
import base64
import html
from datetime import date
from pathlib import Path

from core.design_tokens import theme_block, SVG_CLASSES_CSS

# Your original logo (assets/logo_raw.svg) exported as assets/logo.png.
# Loaded at runtime and embedded as a data URI so every printable HTML/PDF
# report carries the logo self-contained (works offline and in print pop-ups).
_LOGO_PATH = Path(__file__).resolve().parent.parent / "assets" / "logo.png"
_LOGO_B64 = base64.b64encode(_LOGO_PATH.read_bytes()).decode() if _LOGO_PATH.exists() else ""
LOGO_SVG = (
    f'<img src="data:image/png;base64,{_LOGO_B64}" alt="BuildMinAI" '
    f'style="display:block;height:40px;width:auto;border-radius:4px"/>'
)

CSS = """.bm-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:12px 0}
.bm-box{background:var(--bm-card);color:var(--bm-text);border:1px solid var(--bm-border);border-top:5px solid var(--bm-text-heading);border-radius:8px;padding:14px 16px;break-inside:avoid;page-break-inside:avoid}
.bm-box h4{margin:0 0 4px;font:700 14px 'Segoe UI',Arial,sans-serif;color:var(--bm-muted);text-transform:uppercase;letter-spacing:.35px}
.bm-big{font:800 30px 'Segoe UI',Arial,sans-serif;line-height:1.15;color:var(--bm-text);font-variant-numeric:tabular-nums}
.bm-sub{font-size:12.5px;color:var(--bm-muted);margin:6px 0 10px}
.bm-b{display:inline-block;font:700 11.5px 'Segoe UI',Arial,sans-serif;padding:3px 10px;border-radius:99px;background:var(--bm-panel);color:var(--bm-text)}
.bm-b.ok{background:var(--bm-success-bg);color:var(--bm-success-text)}
.bm-b.bad{background:var(--bm-error-bg);color:var(--bm-error-text)}
.bm-b.warn{background:var(--bm-warning-bg);color:var(--bm-warning-text)}
.bm-crit{font-size:12px;border-top:1px dashed var(--bm-border);padding-top:7px;margin:6px 0 10px;color:var(--bm-muted)}
.bm-callout{background:var(--bm-info-bg);border:1px solid var(--bm-border);border-left:5px solid var(--bm-text-heading);border-radius:6px;padding:10px 14px;margin:10px 0;font-size:13px;break-inside:avoid;page-break-inside:avoid}
.bm-callout.ok{background:var(--bm-success-bg);border-left-color:var(--bm-success-border);color:var(--bm-success-text)}
.bm-callout.bad{background:var(--bm-error-bg);border-left-color:var(--bm-error-border);color:var(--bm-error-text)}
.bm-t{border-collapse:collapse;width:100%;font:12px 'Segoe UI',Arial,sans-serif;color:var(--bm-text);background:var(--bm-table-body-bg);margin:6px 0 12px;font-variant-numeric:tabular-nums}
.bm-t thead{display:table-header-group}
.bm-t tr{break-inside:avoid;page-break-inside:avoid}
.bm-t th{background:var(--bm-table-header-bg);color:var(--bm-table-header-text);padding:8px 10px;text-align:right;font-weight:700;letter-spacing:.2px;border:1px solid var(--bm-table-header-bg)}
.bm-t td{border-bottom:1px solid var(--bm-table-border);border-left:1px solid var(--bm-table-border);border-right:1px solid var(--bm-table-border);padding:6px 10px;text-align:right}
.bm-t tbody tr:nth-child(even){background:var(--bm-table-zebra)}
.bm-t th:first-child,.bm-t td:first-child{text-align:left}
.ok{color:var(--bm-success-text);font-weight:700}
.bad{color:var(--bm-error-text);font-weight:700}
.bm-diag{background:var(--bm-card);border:1px solid var(--bm-border);border-radius:8px;padding:10px;margin:8px 0 12px;text-align:center;break-inside:avoid;page-break-inside:avoid}"""

WORKSPACE_CSS = """[data-testid="stMetric"]{background:var(--bm-card);border:1px solid var(--bm-table-border);border-top:3px solid var(--bm-text-heading);border-radius:8px;padding:10px 14px;box-shadow:var(--bm-shadow)}
[data-testid="stMetricLabel"]{font-weight:600;color:var(--bm-muted)}
[data-testid="stMetricValue"]{color:var(--bm-text-heading);font-weight:800}
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:10px !important}
.stButton>button,.stDownloadButton>button{border-radius:7px;font-weight:600}
[data-baseweb="tab-list"]{gap:6px}
[data-baseweb="tab"]{border-radius:7px 7px 0 0;padding:8px 14px;font-weight:600}"""

APP_CSS = f"<style>{CSS}{WORKSPACE_CSS}</style>"


PRINT_CSS = """*{box-sizing:border-box;-webkit-print-color-adjust:exact !important;print-color-adjust:exact !important}
body{font:12.5px/1.45 'Segoe UI',Arial,Helvetica,sans-serif;color:var(--bm-text);margin:0;padding:24px 28px;background:var(--bm-secondary)}
.bm-sheet{max-width:1040px;margin:0 auto;background:var(--bm-card);padding:26px 30px;border:1px solid var(--bm-border);border-radius:8px;box-shadow:var(--bm-shadow)}
.bm-head{display:flex;justify-content:space-between;align-items:center;gap:16px;border-bottom:3px solid var(--bm-link);padding-bottom:12px;margin-bottom:16px}
.bm-head-mid{flex:1;text-align:center}
.bm-doc-tag{font:700 10px 'Segoe UI',Arial,sans-serif;letter-spacing:.9px;text-transform:uppercase;color:var(--bm-muted);margin-bottom:3px}
.bm-head img{max-height:48px}
h1{font:800 20px 'Segoe UI',Arial,sans-serif;margin:0;color:var(--bm-text-heading)}
h2{font:700 14px 'Segoe UI',Arial,sans-serif;margin:18px 0 8px;padding:5px 10px;background:var(--bm-info-bg);border-left:5px solid var(--bm-link);border-bottom:1px solid var(--bm-border);color:var(--bm-text-heading);break-after:avoid;page-break-after:avoid}
.bm-meta-strip{display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;font-size:11px;color:var(--bm-muted);background:var(--bm-info-bg);border:1px solid var(--bm-border);border-radius:6px;padding:6px 12px;margin-bottom:14px}
.bm-info{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px 18px;margin-bottom:12px;background:var(--bm-info-bg);border:1px solid var(--bm-table-border);border-radius:6px;padding:12px 14px;break-inside:avoid;page-break-inside:avoid}
.bm-info div{font-size:12.5px;font-weight:600;color:var(--bm-text)}
.bm-info span{color:var(--bm-muted);font-size:10.5px;font-weight:700;text-transform:uppercase;letter-spacing:.35px;display:block;margin-bottom:1px}
.bm-sign{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;margin-top:30px;break-inside:avoid;page-break-inside:avoid}
.bm-sign div{border:1px solid var(--bm-table-border);border-top:3px solid var(--bm-text-heading);border-radius:6px;padding:28px 12px 10px;font-size:11.5px;background:var(--bm-card);color:var(--bm-text)}
.bm-sign b{color:var(--bm-text-heading);font-size:12.5px}
.bm-foot{margin-top:22px;border-top:2px solid var(--bm-border);padding-top:8px;font-size:10.5px;color:var(--bm-muted);display:flex;justify-content:space-between;gap:12px}
.bm-toolbar{max-width:1040px;margin:0 auto 12px;display:flex;justify-content:space-between;align-items:center}
.bm-btn{font:700 13px 'Segoe UI',Arial,sans-serif;background:var(--bm-button-bg);color:var(--bm-button-text);border:0;border-radius:6px;padding:9px 18px;cursor:pointer}
.bm-btn:hover{background:var(--bm-button-hover)}
@page{size:A4 portrait;margin:12mm 11mm 14mm 11mm}
@media print{
  body{margin:0;padding:0;background:var(--bm-secondary)}
  .bm-sheet{max-width:none;border:0;border-radius:0;box-shadow:none;padding:0}
  .bm-noprint{display:none !important}
  svg{max-width:100% !important;break-inside:avoid;page-break-inside:avoid}
}
@page { size: A4 landscape; margin: 12mm; }
table { width: 100%; border-collapse: collapse; font-size: 9pt; }
thead { display: table-header-group; }
tr { page-break-inside: avoid; }
h2 { page-break-after: avoid; }"""


def shell(title, body, company_logo=None, autoprint=False):
    left = LOGO_SVG
    right = f'<img src="{company_logo}" alt="Company logo">' if company_logo else '<span class="bm-b">A4 Engineering Report</span>'
    btn = (
        ""
        if autoprint
        else '<div class="bm-toolbar bm-noprint">'
             '<span style="font-size:12px;color:#51627C">Preview mode &mdash; use Print / Save as PDF for an A4 engineering submittal.</span>'
             '<button class="bm-btn" onclick="window.print()">Print / Save as PDF</button>'
             '</div>'
    )
    auto = "<script>window.onload=function(){setTimeout(function(){window.print()},400)}</script>" if autoprint else ""
    today_str = f"{date.today():%d %b %Y}"
    return (
        f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{html.escape(title)}</title>"
        f"<style>{theme_block(False)}{CSS}{PRINT_CSS}{SVG_CLASSES_CSS}</style></head><body>{btn}<div class='bm-sheet'>"
        f"<div class='bm-head'><div>{left}</div>"
        f"<div class='bm-head-mid'><div class='bm-doc-tag'>BuildMinAI &bull; Engineering Calculation &amp; Site Report</div><h1>{html.escape(title)}</h1></div>"
        f"<div>{right}</div></div>"
        f"<div class='bm-meta-strip'><span><b>Issued:</b> {today_str}</span>"
        f"<span><b>Standard:</b> Construction &amp; Design Control</span>"
        f"<span><b>Verification:</b> Independent Engineer Review Required</span></div>"
        f"{body}"
        f"<div class='bm-foot'><span>Generated by BuildMinAI on {today_str}</span>"
        f"<span>Calculations and templates support, and do not replace, review by a licensed engineer.</span></div>"
        f"</div>{auto}</body></html>"
    )


def show_html(markup, height):
    """Embed an HTML string; uses st.iframe on new Streamlit, components.html on older versions."""
    import streamlit as st
    if hasattr(st, "iframe"):
        st.iframe(markup, height=height)
    else:
        import streamlit.components.v1 as c
        c.html(markup, height=height, scrolling=True)


def print_button(printable_html):
    """Button that opens a clean report window and prints it. Needs pop-ups allowed."""
    import json
    js = json.dumps(printable_html).replace("</", "<\\/")
    show_html(
        "<style>" + theme_block(False) + "</style>"
        "<button onclick='go()' style=\"font:600 14px 'Segoe UI',Arial,sans-serif;background:var(--bm-button-bg);color:var(--bm-button-text);border:0;"
        "border-radius:7px;padding:10px 18px;cursor:pointer;width:100%\">Print / Save as PDF</button>"
        "<script>function go(){var w=window.open('','_blank');if(w){w.document.write(" + js + ");w.document.close();}}</script>",
        48,
    )


def _highlight_status_cells(markup: str) -> str:
    """Style common engineering status keywords cleanly in HTML report tables."""
    for good in ("Pass", "PASS", "Safe", "SAFE", "OK", "Accepted", "Satisfactory", "Adequate", "Normal"):
        markup = markup.replace(f">{good}<", f'><span class="bm-b ok">{good}</span><')
    for bad in ("Fail", "FAIL", "Unsafe", "UNSAFE", "Retest", "Not accepted", "Below criterion", "Overdue", "Spike Alert", "Revise", "Tension"):
        markup = markup.replace(f">{bad}<", f'><span class="bm-b bad">{bad}</span><')
    return markup


# ---- shared report helpers used by every tool page ----
def table_html(df):
    raw = df.to_html(index=False, border=0, classes="bm-t", float_format=lambda v: f"{v:,.2f}")
    return _highlight_status_cells(raw)


def info_html(info, heading="Details"):
    cells = "".join(f"<div><span>{html.escape(str(k))}</span>{html.escape(str(v)) or '-'}</div>" for k, v in info.items())
    return f"<h2>{html.escape(heading)}</h2><div class='bm-info'>{cells}</div>"


def sign_html(names):
    cells = "".join(
        f"<div><b>{html.escape(n) or '&nbsp;'}</b><br>{r}<br><span style='color:var(--bm-muted)'>Date: ____________</span></div>"
        for n, r in zip(names, ("Prepared by", "Checked by", "Approved by"))
    )
    return f"<div class='bm-sign'>{cells}</div>"


def signatories():
    import streamlit as st
    with st.expander("Signatories for the report"):
        x, y, z = st.columns(3)
        return [x.text_input("Prepared by (name, designation)", ""), y.text_input("Checked by", ""), z.text_input("Approved by", "")]


def actions(top, title, body, filename, extra=None):
    """Fill the 'top' container with Print and Download buttons. extra = (label, data, file_name)."""
    import streamlit as st
    page, printable = shell(title, body), shell(title, body, autoprint=True)
    with top:
        c = st.columns(3)
        with c[0]:
            print_button(printable)
        c[1].download_button("Download report (HTML)", page, filename + ".html", mime="text/html", width="stretch")
        if extra:
            c[2].download_button(extra[0], extra[1], extra[2], width="stretch")
    return page
