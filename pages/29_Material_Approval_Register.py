import os
from datetime import date
import pandas as pd
import streamlit as st

st.set_page_config(page_title="BuildMinAI", page_icon="assets/logo.png" if os.path.exists("assets/logo.png") else "🏗️", layout="wide")
from core.auth import require_login
from core.brand import info_html, sign_html, signatories, table_html
from core.green_calc import REG_COLS, REG_STATUS, register_metrics, register_sample
from core.green_ui import footer, publish, xlsx_bytes

require_login()
from core.ui import shell
shell(__file__)
ss = st.session_state
st.title("Material Approval Register")
st.caption("Track material submittals from submission to approval | Overdue alerts | Export and print")
top = st.container()
st.divider()
ver = ss.get("reg_ver", 0)
if "reg_seed" not in ss:
    ss["reg_seed"] = register_sample()

st.header("1. Register")
c1, c2, c3 = st.columns([2, 1, 1])
up = c1.file_uploader("Load a saved register (Excel)", type=["xlsx"], key=f"reg_up_{ver}")
if up is not None:
    try:
        loaded = pd.read_excel(up)
        for c in REG_COLS:
            if c not in loaded.columns:
                loaded[c] = None
        loaded = loaded[REG_COLS]
        for c in ("Submitted", "Response date"):
            loaded[c] = pd.to_datetime(loaded[c], errors="coerce").dt.date
        ss["reg_seed"], ss["reg_ver"] = loaded, ver + 1
        st.rerun()
    except Exception as err:
        st.error(f"Could not read the file: {err}")
review = c2.number_input("Review period (days)", 1, 90, 14, help="A submittal still pending after this many days is marked OVERDUE.")
if c3.button("Start a blank register", width="stretch"):
    ss["reg_seed"], ss["reg_ver"] = pd.DataFrame({c: pd.Series([None] * 3, dtype="object") for c in REG_COLS}).assign(Status="Submitted"), ver + 1
    st.rerun()
st.caption("Add rows at the bottom, set the status when the engineer responds. Download the Excel file to save your work, then load it again next time.")
edited = st.data_editor(ss["reg_seed"], key=f"reg_ed_{ver}", num_rows="dynamic", hide_index=True, width="stretch", column_config={
    "Status": st.column_config.SelectboxColumn("Status", options=REG_STATUS, required=True),
    "Submitted": st.column_config.DateColumn("Submitted", format="DD MMM YYYY"),
    "Response date": st.column_config.DateColumn("Response date", format="DD MMM YYYY")})
reg = register_metrics(edited.dropna(how="all"), date.today(), int(review))
if reg.empty:
    st.info("Add your first submittal above.")
    st.stop()

st.header("2. Status")
cnt = reg["Status"].value_counts()
k = st.columns(5)
k[0].metric("Total submittals", len(reg))
k[1].metric("Approved", int(cnt.get("Approved", 0) + cnt.get("Approved as noted", 0)))
k[2].metric("Pending review", int(cnt.get("Submitted", 0) + cnt.get("Under review", 0)))
k[3].metric("Rejected / resubmit", int(cnt.get("Rejected", 0) + cnt.get("Resubmit", 0)))
k[4].metric("Overdue", int((reg["Overdue"] == "OVERDUE").sum()))
if (reg["Overdue"] == "OVERDUE").any():
    st.error("Overdue submittals: " + ", ".join(reg.loc[reg["Overdue"] == "OVERDUE", "Ref no."].astype(str)))
f1, f2 = st.columns([3, 1])
show = f1.multiselect("Show status", REG_STATUS, default=REG_STATUS)
only_od = f2.checkbox("Overdue only", False)
view = reg[reg["Status"].isin(show)]
if only_od:
    view = view[view["Overdue"] == "OVERDUE"]
st.dataframe(view, hide_index=True, width="stretch")
st.bar_chart(cnt)

project = st.text_input("Project name (for the report)", "")
out = reg.copy()
for c in ("Submitted", "Response date"):
    out[c] = pd.to_datetime(out[c], errors="coerce").dt.strftime("%d %b %Y").fillna("")
publish(top, "Material Approval Register", info_html({"Project": project, "Review period": f"{review} days", "Report date": date.today().strftime("%d %b %Y")}) +
        table_html(out.fillna("")) + sign_html(signatories()), "material_register",
        extra=("Download Excel", xlsx_bytes({"Register": edited.dropna(how="all")}), "BuildMinAI_Material_Register.xlsx"))
footer()