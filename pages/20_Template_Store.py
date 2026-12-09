from core.auth import require_login
from core.store import save_load

require_login()
from core.ui import shell
shell(__file__)

import html
import io
import zipfile
from datetime import date
import pandas as pd
import streamlit as st

from core.brand import APP_CSS, actions, info_html, sign_html, signatories, table_html
from core.data_templates import (
    TEMPLATE_CATALOG,
    build_template_excel,
    safe_page_link,
    sanitize_filename,
    template_dataframe,
)

st.markdown(APP_CSS, unsafe_allow_html=True)
st.title("Engineering template store")
st.caption("Standardized, formula-ready Excel workbooks, CSV schemas, and printable forms tailored for civil & construction engineering teams.")
top = st.container()

# Project metadata stamped into every downloaded template
with st.expander("Project header details (stamped into all downloaded templates)", expanded=True):
    p1, p2, p3 = st.columns(3)
    project_name = p1.text_input("Project", "")
    contract_no = p2.text_input("Contract No.", "")
    prepared_by = p3.text_input("Prepared By", "")
    p4, p5, p6 = st.columns(3)
    client = p4.text_input("Client / Employer", "")
    contractor = p5.text_input("Contractor", "")
    consultant = p6.text_input("Consultant / Engineer", "")

project_meta = {
    "Project": project_name,
    "Contract No.": contract_no,
    "Prepared By": prepared_by,
    "Client": client,
    "Contractor": contractor,
    "Consultant": consultant,
}

# Build full ZIP bundle of all templates on demand
def _build_bundle_zip(meta: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for tpl in TEMPLATE_CATALOG:
            folder = sanitize_filename(tpl["category"])
            fname = f"{folder}/{tpl['id']}.xlsx"
            zf.writestr(fname, build_template_excel(tpl, meta))
    buf.seek(0)
    return buf.getvalue()

# KPIs & Filters
categories = sorted({t["category"] for t in TEMPLATE_CATALOG})
linked_count = sum(1 for t in TEMPLATE_CATALOG if t.get("page_link"))

k1, k2, k3, k4 = st.columns(4)
k1.metric("Standard templates", len(TEMPLATE_CATALOG))
k2.metric("Engineering disciplines", len(categories))
k3.metric("Direct tool integrations", linked_count)
with k4:
    st.download_button(
        "Download All Templates (.zip)",
        data=_build_bundle_zip(project_meta),
        file_name="BuildMinAI_Engineering_Templates.zip",
        mime="application/zip",
        width="stretch",
    )

f1, f2 = st.columns([2, 1])
query = f1.text_input("Search templates (e.g. BOQ, FIDIC, IS 456, BBS, Cube, Compaction, IPC)", "")
sel_cat = f2.selectbox("Discipline", ["All"] + categories)

filtered = []
q_low = query.strip().lower()
for tpl in TEMPLATE_CATALOG:
    if sel_cat != "All" and tpl["category"] != sel_cat:
        continue
    if q_low:
        haystack = " ".join([tpl["title"], tpl["category"], tpl["standard"], tpl["summary"], " ".join(tpl["columns"])]).lower()
        if q_low not in haystack:
            continue
    filtered.append(tpl)

if not filtered:
    st.info("No templates matched your search. Showing full library.")
    filtered = TEMPLATE_CATALOG

st.subheader(f"Template catalog ({len(filtered)})")

# Catalog cards (2 columns)
for idx in range(0, len(filtered), 2):
    cols = st.columns(2)
    for offset, col in enumerate(cols):
        if idx + offset >= len(filtered):
            continue
        tpl = filtered[idx + offset]
        with col:
            with st.container(border=True):
                badge = f"<span class='bm-b'>{html.escape(tpl['category'])}</span> <span class='bm-b ok'>{html.escape(tpl['standard'])}</span>"
                st.markdown(badge, unsafe_allow_html=True)
                st.markdown(f"**{tpl['title']}**")
                st.caption(tpl["summary"])
                b1, b2, b3 = st.columns(3)
                xlsx_bytes = build_template_excel(tpl, project_meta)
                b1.download_button(
                    "Excel (.xlsx)",
                    data=xlsx_bytes,
                    file_name=f"{tpl['id']}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key=f"dl_x_{tpl['id']}",
                    width="stretch",
                )
                csv_bytes = template_dataframe(tpl).to_csv(index=False).encode("utf-8")
                b2.download_button(
                    "CSV (.csv)",
                    data=csv_bytes,
                    file_name=f"{tpl['id']}.csv",
                    mime="text/csv",
                    key=f"dl_c_{tpl['id']}",
                    width="stretch",
                )
                if b3.button("Inspect / Edit", key=f"sel_{tpl['id']}", width="stretch"):
                    st.session_state["tpl_selected_id"] = tpl["id"]
                if tpl.get("page_link"):
                    safe_page_link(tpl["page_link"], tpl["page_label"], icon="🚀")

# Interactive Inspector & Customizer
st.divider()
st.subheader("Template inspector & customizer")
titles_map = {t["id"]: t for t in TEMPLATE_CATALOG}
default_id = st.session_state.get("tpl_selected_id", filtered[0]["id"])
if default_id not in titles_map:
    default_id = filtered[0]["id"]

selected_id = st.selectbox(
    "Choose template to preview, customize rows, or print as PDF form",
    options=list(titles_map.keys()),
    index=list(titles_map.keys()).index(default_id),
    format_func=lambda tid: f"{titles_map[tid]['title']} ({titles_map[tid]['standard']})",
)
active_tpl = titles_map[selected_id]
st.caption(f"**Columns:** {', '.join(active_tpl['columns'])}")

preview_df = template_dataframe(active_tpl)
edited_tpl_df = st.data_editor(
    preview_df,
    num_rows="dynamic",
    width="stretch",
    key=f"tpl_editor_{selected_id}",
)

custom_tpl = dict(active_tpl)
custom_tpl["rows"] = edited_tpl_df.fillna("").values.tolist()
# Keep standard Excel formulas if user did not modify row count/cells, or export edited rows cleanly
has_formulas = any(isinstance(v, str) and v.startswith("=") for row in custom_tpl["rows"] for v in row)
if not has_formulas:
    custom_tpl["total_col"] = None
    custom_tpl["extra_summary"] = None

c_dl1, c_dl2 = st.columns(2)
c_dl1.download_button(
    "Download customized Excel (.xlsx)",
    data=build_template_excel(custom_tpl, project_meta),
    file_name=f"{active_tpl['id']}_custom.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    width="stretch",
)
c_dl2.download_button(
    "Download customized CSV (.csv)",
    data=edited_tpl_df.to_csv(index=False),
    file_name=f"{active_tpl['id']}_custom.csv",
    mime="text/csv",
    width="stretch",
)

# Project Custom Template Register (Saved per Supabase project when signed in)
st.divider()
st.subheader("Project custom template register")
st.caption("Maintain your firm's or contract's approved forms, document numbers, and revision status.")
ss = st.session_state
default_custom_reg = pd.DataFrame([
    {"Form Code": "FRM-QA-01", "Template Name": "Pour Card / Pre-Concrete Checklist", "Discipline": "QA/QC", "Revision": "Rev 02", "Owner": "QA/QC Engineer", "Status": "Approved"},
    {"Form Code": "FRM-SITE-04", "Template Name": "Borrow Pit Material Clearance Form", "Discipline": "Earthwork", "Revision": "Rev 01", "Owner": "Materials Engineer", "Status": "Approved"},
    {"Form Code": "FRM-COM-02", "Template Name": "Subcontractor Monthly Measurement Sheet", "Discipline": "Commercial", "Revision": "Rev 03", "Owner": "QS Lead", "Status": "In Review"},
])
ss.setdefault("custom_tpl_reg", default_custom_reg)
ss.setdefault("custom_tpl_reg_ver", 0)
reg_ed = st.data_editor(
    ss["custom_tpl_reg"],
    num_rows="dynamic",
    width="stretch",
    key=f"custom_tpl_ed_{ss['custom_tpl_reg_ver']}",
    column_config={
        "Status": st.column_config.SelectboxColumn(options=["Draft", "In Review", "Approved", "Superseded"]),
    },
)
save_load("template_store", "custom_tpl_reg", reg_ed, ver_key="custom_tpl_reg_ver")

# Printable report for the active template
names = signatories()
rep_info = {
    "Template": active_tpl["title"],
    "Standard": active_tpl["standard"],
    "Discipline": active_tpl["category"],
    "Project": project_name,
    "Contract No.": contract_no,
    "Client": client,
    "Contractor": contractor,
    "Consultant": consultant,
    "Date": date.today().strftime("%d %b %Y"),
}
body = (
    info_html(rep_info)
    + f"<h2>{html.escape(active_tpl['title'])}</h2>"
    + f"<p style='font-size:12px;color:#51627C'>{html.escape(active_tpl['summary'])}</p>"
    + table_html(edited_tpl_df.fillna(""))
    + "<h2>Project custom form register</h2>"
    + table_html(reg_ed.fillna(""))
    + sign_html(names)
)
actions(
    top,
    f"Template — {active_tpl['title']}",
    body,
    f"template_{active_tpl['id']}",
    extra=(
        "Download template (Excel)",
        build_template_excel(custom_tpl, project_meta),
        f"{active_tpl['id']}.xlsx",
    ),
)
