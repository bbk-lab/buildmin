from core.auth import require_login
require_login()
from core.ui import shell
shell(__file__)
from core.brand import actions, info_html, sign_html, signatories, table_html
from io import BytesIO
import pandas as pd
import streamlit as st
from core.boq import load_boq, sample_boq

st.title("IPC / running bill")
top = st.container()
up = st.file_uploader("BOQ file (xlsx or csv)", type=["xlsx", "csv"])
if st.button("Use sample BOQ"):
    st.session_state["ipc_boq"] = sample_boq()
if up:
    try:
        st.session_state["ipc_boq"] = load_boq(up)
    except Exception as e:
        st.error(str(e)); st.stop()
boq = st.session_state.get("ipc_boq")
if boq is None:
    st.info("Upload a BOQ or use the sample to start."); st.stop()

st.subheader("Enter cumulative quantities to date")
base = boq.assign(**{"Previous qty": 0.0, "Cumulative qty": 0.0})
ed = st.data_editor(base, key="ipc_editor", disabled=["Sl", "Item", "Unit", "Qty", "Rate"])
ed["This bill qty"] = ed["Cumulative qty"] - ed["Previous qty"]
ed["Previous amount"] = ed["Previous qty"] * ed["Rate"]
ed["This bill amount"] = ed["This bill qty"] * ed["Rate"]
ed["Cumulative amount"] = ed["Cumulative qty"] * ed["Rate"]
over = ed[ed["Cumulative qty"] > ed["Qty"]]
if len(over):
    st.warning("Cumulative quantity exceeds BOQ quantity for: " + ", ".join(over["Item"]) + ". Treat as variation.")
if (ed["This bill qty"] < 0).any():
    st.error("Some items have a negative bill quantity. Check previous and cumulative quantities.")

a, b, c, d = st.columns(4)
ret = a.number_input("Retention %", 0.0, 20.0, 5.0)
vat = b.number_input("VAT %", 0.0, 30.0, 13.0)
adv = c.number_input("Advance recovery (NPR)", 0.0, value=0.0)
adj = d.number_input("Price adjustment (NPR)", value=0.0)

gross = ed["This bill amount"].sum()
base_amt = gross + adj
summary = pd.DataFrame([
    ("Work done this bill", gross), ("Price adjustment", adj), ("VAT", base_amt * vat / 100),
    (f"Less retention {ret:g}%", -base_amt * ret / 100), ("Less advance recovery", -adv)], columns=["Particular", "NPR"])
net = summary["NPR"].sum()
summary.loc[len(summary)] = ["NET PAYABLE", net]
st.dataframe(summary, hide_index=True)
st.metric("Cumulative work done (NPR)", f"{ed['Cumulative amount'].sum():,.2f}")
st.metric("Progress against BOQ value", f"{100 * ed['Cumulative amount'].sum() / (boq.Qty * boq.Rate).sum():.1f}%")

out = BytesIO()
with pd.ExcelWriter(out, engine="openpyxl") as w:
    ed.to_excel(w, sheet_name="Bill items", index=False)
    summary.to_excel(w, sheet_name="Summary", index=False)
st.download_button("Download IPC (Excel)", out.getvalue(), "ipc.xlsx")

with st.expander("Bill details for the report"):
    q1, q2, q3, q4 = st.columns(4)
    info = {"Project": q1.text_input("Project", ""), "Contract no.": q2.text_input("Contract no.", ""),
            "Bill no.": q3.text_input("Bill no.", "IPC-01"), "Period": q4.text_input("Period", "")}
names = signatories()
cols = ["Sl", "Item", "Unit", "Qty", "Rate", "Previous qty", "Cumulative qty", "This bill qty", "This bill amount", "Cumulative amount"]
items = ed[ed["Cumulative qty"] != 0][cols] if (ed["Cumulative qty"] != 0).any() else ed[cols]
body = (info_html(info) + "<h2>Bill items</h2>" + table_html(items) + "<h2>Payment summary</h2>" + table_html(summary) + sign_html(names))
actions(top, "Interim Payment Certificate", body, "ipc")
