import os
from datetime import date
import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="BuildMinAI", page_icon="assets/logo.png" if os.path.exists("assets/logo.png") else "🏗️", layout="wide")
from core.auth import require_login
from core.brand import info_html, sign_html, signatories, table_html
from core.green_calc import density_blank, density_sample, evaluate_density
from core.green_ui import XLSX, footer, publish, xlsx_bytes

require_login()
from core.ui import shell
shell(__file__)
ss = st.session_state
st.title("Field Density and Compaction")
st.caption("Sand replacement (IS 2720 Part 28) | Core cutter (IS 2720 Part 29) | Relative compaction and acceptance")
top = st.container()
st.divider()
method = st.radio("Test method", ["Sand replacement", "Core cutter"], horizontal=True)
m = "sand" if method.startswith("Sand") else "core"

st.header("1. Calibration and requirement")
c = st.columns(4)
if m == "sand":
    p = {"sand_density": c[0].number_input("Bulk density of sand (g/cc)", 0.5, 3.0, 1.45, 0.01, format="%.3f", help="From the calibrating container."),
         "cone": c[1].number_input("Sand in cone (g)", 0.0, value=1700.0, step=10.0)}
else:
    p = {"mass_cutter": c[0].number_input("Mass of empty cutter (g)", 0.0, value=1000.0, step=1.0),
         "d": c[1].number_input("Cutter inside diameter (cm)", 1.0, value=10.0, step=0.1),
         "h": c[2].number_input("Cutter height (cm)", 1.0, value=12.7, step=0.1)}
d = st.columns(4)
p["mdd"] = d[0].number_input("Max dry density, MDD (g/cc)", 0.5, 3.5, 1.85, 0.01, format="%.3f", help="From the Proctor test for this material.")
p["req"] = d[1].number_input("Required compaction (%)", 50.0, 105.0, 95.0, 0.5)
p["omc"] = d[2].number_input("OMC (%), 0 = ignore", 0.0, 40.0, 0.0, 0.5)
p["omc_tol"] = d[3].number_input("OMC tolerance (± %)", 0.0, 10.0, 2.0, 0.5)
a, b = st.columns(2)
project = a.text_input("Project name (for the report)", "")
location = b.text_input("Road / structure and layer", "")

st.header("2. Enter the test data")
key, ver = f"fd_seed_{m}", ss.get("fd_ver", 0)
if key not in ss:
    ss[key] = density_sample(m)
b1, b2 = st.columns(2)
if b1.button("Load sample tests", width="stretch"):
    ss[key], ss["fd_ver"] = density_sample(m), ver + 1
    st.rerun()
if b2.button("Clear table", width="stretch"):
    ss[key], ss["fd_ver"] = density_blank(m), ver + 1
    st.rerun()
st.caption("Grams and centimetres. Moisture comes from the oven-dry can readings. Add rows at the bottom.")
edited = st.data_editor(ss[key], key=f"fd_ed_{m}_{ver}", num_rows="dynamic", hide_index=True, width="stretch")
res = evaluate_density(edited, m, p)
valid = res[res["Status"] != "Check inputs"]
if valid.empty:
    st.info("Enter at least one complete test to see results.")
    st.stop()

st.header("3. Results")
n, ok = len(valid), int((valid["Status"] == "Pass").sum())
k = st.columns(4)
k[0].metric("Tests evaluated", n)
k[1].metric("Passed", f"{ok} ({ok / n * 100:.0f} %)")
k[2].metric("Lowest compaction", f"{valid['Compaction (%)'].min():.1f} %")
k[3].metric("Average compaction", f"{valid['Compaction (%)'].mean():.1f} %")
if ok == n:
    st.success("All tests meet the required compaction.")
else:
    st.error(f"{n - ok} test(s) below {p['req']:g} %. Recompact and retest those locations.")
if (res["Remark"] != "").any():
    st.warning("Some tests have moisture outside the OMC tolerance. See the remark column.")
st.dataframe(res, hide_index=True, width="stretch")
chart_df = valid.assign(Test=valid["Chainage"].astype(str) + " " + valid["Layer"].astype(str))
bars = alt.Chart(chart_df).mark_bar().encode(x=alt.X("Test:N", sort=None, title=""), y=alt.Y("Compaction (%):Q", scale=alt.Scale(zero=False)),
                                            color=alt.Color("Status:N", scale=alt.Scale(domain=["Pass", "Fail - recompact"], range=["#126B52", "#C0392B"])), tooltip=["Test", "Compaction (%)", "Status"])
rule = alt.Chart(pd.DataFrame({"y": [p["req"]]})).mark_rule(strokeDash=[5, 4], color="#13294B").encode(y="y:Q")
st.altair_chart(bars + rule, width="stretch")
st.caption(f"Dashed line = required compaction ({p['req']:g} % of MDD {p['mdd']:g} g/cc).")

info = {"Project": project, "Location / layer": location, "Method": method, "Max dry density": f"{p['mdd']:g} g/cc",
        "Required compaction": f"{p['req']:g} %", "Report date": date.today().strftime("%d %b %Y")}
summary = pd.DataFrame({"Particular": ["Tests evaluated", "Passed", "Failed", "Lowest compaction", "Average compaction"],
                        "Value": [n, ok, n - ok, f"{valid['Compaction (%)'].min():.1f} %", f"{valid['Compaction (%)'].mean():.1f} %"]})
publish(top, "Field Density Test Report", info_html(info) + "<h2>Summary</h2>" + table_html(summary) + "<h2>Test results</h2>" + table_html(res.fillna("")) + sign_html(signatories()),
        "field_density", extra=("Download Excel", xlsx_bytes({"Results": res, "Summary": summary}), "BuildMinAI_Field_Density.xlsx"))
footer()