from core.auth import require_login
from core.store import save_load
require_login()
from core.ui import shell
shell(__file__)
from core.brand import actions, info_html, sign_html, signatories, table_html
import pandas as pd
import streamlit as st

st.title("Variation order tracker")
top = st.container()
contract = st.number_input("Contract value (NPR)", 1.0, value=50_000_000.0, step=100000.0)
start = pd.DataFrame([
    {"VO no": "VO-01", "Description": "Extra rock excavation", "Type": "Addition", "Qty": 500.0, "Rate": 1380.0, "Status": "Approved"},
    {"VO no": "VO-02", "Description": "Omit 2 culverts", "Type": "Omission", "Qty": 20.0, "Rate": 15400.0, "Status": "Proposed"},
])
ed = st.data_editor(st.session_state.get("vo_df", start), num_rows="dynamic", key=f"vo_ed_{st.session_state.get('vo_df_ver', 0)}", column_config={
    "Type": st.column_config.SelectboxColumn(options=["Addition", "Omission"]),
    "Status": st.column_config.SelectboxColumn(options=["Proposed", "Approved", "Rejected"])})
save_load("variation", "vo_df", ed)
ed = ed.fillna({"Qty": 0.0, "Rate": 0.0})
ed["Amount (NPR)"] = ed["Qty"] * ed["Rate"] * ed["Type"].map({"Addition": 1, "Omission": -1}).fillna(1)
st.dataframe(ed, hide_index=True)
tot = ed.groupby("Status")["Amount (NPR)"].sum()
a, b, c = st.columns(3)
a.metric("Approved net (NPR)", f"{tot.get('Approved', 0):,.0f}")
b.metric("Proposed net (NPR)", f"{tot.get('Proposed', 0):,.0f}")
c.metric("Approved as % of contract", f"{100 * tot.get('Approved', 0) / contract:.2f}%")
limit = st.number_input("Variation limit % (set from your contract)", 0.0, 100.0, 15.0)
if abs(tot.get("Approved", 0)) / contract * 100 > limit:
    st.error("Approved variations exceed your set limit.")
st.download_button("Download (CSV)", ed.to_csv(index=False), "variations.csv")

with st.expander("Details for the report"):
    q1, q2 = st.columns(2)
    project = q1.text_input("Project", ""); contract_no = q2.text_input("Contract no.", "")
names = signatories()
sumdf = pd.DataFrame({"Status": tot.index, "Net amount (NPR)": tot.values})
body = (info_html({"Project": project, "Contract no.": contract_no, "Contract value (NPR)": f"{contract:,.0f}", "Variation limit %": limit})
        + "<h2>Variation orders</h2>" + table_html(ed) + "<h2>Summary by status</h2>" + table_html(sumdf) + sign_html(names))
actions(top, "Variation Order Register", body, "variation_orders")
