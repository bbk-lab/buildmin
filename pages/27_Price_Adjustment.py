import os
from datetime import date
import pandas as pd
import streamlit as st

st.set_page_config(page_title="BuildMinAI", page_icon="assets/logo.png" if os.path.exists("assets/logo.png") else "🏗️", layout="wide")
from core.auth import require_login
from core.brand import info_html, sign_html, signatories, table_html
from core.green_calc import price_adjustment
from core.green_ui import footer, publish, xlsx_bytes

require_login()
from core.ui import shell
shell(__file__)
ss = st.session_state
st.title("Price Adjustment")
st.caption("Index formula: Pn = a + b1 (L1/L0) + b2 (M1/M0) + ...  |  Adjustment = work done x (Pn - 1)")
top = st.container()
st.divider()
st.info("Every contract words this clause differently. Enter the coefficients, base indices and conditions exactly as written in your Particular Conditions or bidding document.")

st.header("1. Contract formula")
a, b, c = st.columns(3)
fixed_a = a.number_input("Fixed, non-adjustable part a", 0.0, 1.0, 0.15, 0.01, format="%.3f")
vat_pct = b.number_input("VAT on the adjustment (%)", 0.0, 100.0, 0.0, 0.5, help="Use 13 if VAT is charged on the adjustment. 0 if not.")
thr = c.number_input("Apply only if the change exceeds (%)", 0.0, 50.0, 0.0, 0.5, help="Some contracts apply adjustment only beyond a threshold.")
if "pa_comp" not in ss:
    ss["pa_comp"] = pd.DataFrame({"Component": ["Labour", "Cement", "Steel", "Fuel", "Other materials"], "Coefficient": [0.20, 0.15, 0.15, 0.20, 0.15],
                                  "Base index": [100.0] * 5})
comp = st.data_editor(ss["pa_comp"], key="pa_comp_ed", num_rows="dynamic", hide_index=True, width="stretch")
comp = comp[comp["Component"].fillna("").astype(str).str.strip() != ""].copy()
comp["Component"] = comp["Component"].astype(str).str.strip()
names = list(comp["Component"])
total = fixed_a + pd.to_numeric(comp["Coefficient"], errors="coerce").sum()
if not names:
    st.info("Add at least one component.")
    st.stop()
if len(set(names)) != len(names) or any(n in ("Period", "Work done (NPR)") for n in names):
    st.error("Component names must be unique and cannot be 'Period' or 'Work done (NPR)'.")
    st.stop()
if (pd.to_numeric(comp["Base index"], errors="coerce").fillna(0) <= 0).any():
    st.error("Every component needs a base index above zero.")
    st.stop()
if abs(total - 1) > 0.001:
    st.error(f"a + all coefficients must equal 1.000. They add to {total:.3f}.")
    st.stop()
st.success("Coefficients add to 1.000.")

st.header("2. Work done and current indices")
sig = "|".join(names)
if ss.get("pa_sig") != sig:
    seed = pd.DataFrame({"Period": ["Month 1", "Month 2", "Month 3"], "Work done (NPR)": [2500000.0, 3200000.0, 2800000.0]})
    base = dict(zip(comp["Component"], pd.to_numeric(comp["Base index"])))
    steps = {"Month 1": 1.02, "Month 2": 1.04, "Month 3": 1.07}
    for n in names:
        seed[n] = [round(base[n] * s, 2) for s in steps.values()]
    ss["pa_sig"], ss["pa_seed"] = sig, seed
per = st.data_editor(ss["pa_seed"], key=f"pa_per_{sig}", num_rows="dynamic", hide_index=True, width="stretch")
per = per[per["Period"].fillna("").astype(str).str.strip() != ""]
if per.empty:
    st.stop()
comp_num = comp.assign(Coefficient=pd.to_numeric(comp["Coefficient"]), **{"Base index": pd.to_numeric(comp["Base index"])})
res = price_adjustment(comp_num, per, fixed_a, vat_pct, thr)

st.header("3. Results")
k = st.columns(4)
k[0].metric("Work done", f"NPR {res['Work done (NPR)'].sum():,.2f}")
k[1].metric("Total adjustment", f"NPR {res['Adjustment (NPR)'].sum():,.2f}")
k[2].metric("VAT on adjustment", f"NPR {res['VAT on adjustment (NPR)'].sum():,.2f}")
k[3].metric("Total payable", f"NPR {res['Total payable (NPR)'].sum():,.2f}")
if (res["Check"] != "").any():
    st.warning("Some indices are missing. Fill every index cell for each period.")
st.dataframe(res, hide_index=True, width="stretch")
st.line_chart(res.set_index("Period")[["Price factor Pn"]])
a, b = st.columns(2)
project = a.text_input("Project name (for the report)", "")
contract = b.text_input("Contract no.", "")
info = {"Project": project, "Contract no.": contract, "Formula": f"Pn = {fixed_a:g} + " + " + ".join(f"{r.Coefficient:g} x {r.Component}" for r in comp_num.itertuples()),
        "Threshold": f"{thr:g} %", "Report date": date.today().strftime("%d %b %Y")}
publish(top, "Price Adjustment Statement", info_html(info) + "<h2>Formula components</h2>" + table_html(comp_num) + "<h2>Adjustment by period</h2>" + table_html(res) + sign_html(signatories()),
        "price_adjustment", extra=("Download Excel", xlsx_bytes({"Adjustment": res, "Components": comp_num}), "BuildMinAI_Price_Adjustment.xlsx"))
footer()