from core.auth import require_login
from core.store import save_load
require_login()
from core.ui import shell
shell(__file__)
from core.brand import actions, info_html, sign_html, signatories, table_html
import pandas as pd
import streamlit as st
from core.calcs import rate_build

st.title("Rate analysis builder")
top = st.container()
item = st.text_input("Item of work", "Granular subbase")
unit = st.text_input("Unit of work", "m3")
a, b, c = st.columns(3)
oh = a.number_input("Overhead %", 0.0, 100.0, 15.0)
pr = b.number_input("Profit %", 0.0, 100.0, 10.0)
vat = c.number_input("VAT %", 0.0, 100.0, 13.0)

start = pd.DataFrame([
    {"Type": "Labour", "Resource": "Skilled labour", "Unit": "day", "Qty per unit": 0.20, "Rate (NPR)": 1800.0},
    {"Type": "Labour", "Resource": "Unskilled labour", "Unit": "day", "Qty per unit": 0.80, "Rate (NPR)": 1200.0},
    {"Type": "Material", "Resource": "Aggregate", "Unit": "m3", "Qty per unit": 1.25, "Rate (NPR)": 2400.0},
    {"Type": "Equipment", "Resource": "Roller", "Unit": "hr", "Qty per unit": 0.10, "Rate (NPR)": 4500.0},
])
ed = st.data_editor(st.session_state.get("rate_df", start), num_rows="dynamic", key=f"rate_ed_{st.session_state.get('rate_df_ver', 0)}", column_config={
    "Type": st.column_config.SelectboxColumn(options=["Labour", "Material", "Equipment"])})
save_load("rate", "rate_df", ed)
ed = ed.fillna({"Qty per unit": 0.0, "Rate (NPR)": 0.0})
ed["Amount (NPR)"] = ed["Qty per unit"] * ed["Rate (NPR)"]
st.dataframe(ed.groupby("Type")["Amount (NPR)"].sum().reset_index(), hide_index=True)

r = rate_build(ed["Amount (NPR)"].sum(), oh, pr, vat)
st.subheader(f"Rate per {unit}: {item}")
for k, v in r.items():
    st.write(f"**{k}:** NPR {v:,.2f}")
st.caption("Profit is applied on direct cost plus overhead. VAT is applied last. Change percentages to match your contract.")
st.download_button("Download breakdown (CSV)", ed.to_csv(index=False), f"rate_{item}.csv")

names = signatories()
body = (info_html({"Item": item, "Unit": unit, "Overhead %": oh, "Profit %": pr, "VAT %": vat})
        + "<h2>Resources</h2>" + table_html(ed) + "<h2>Rate build-up</h2>"
        + table_html(pd.DataFrame({"Particular": list(r), "NPR": list(r.values())})) + sign_html(names))
actions(top, "Rate Analysis", body, "rate_analysis")
