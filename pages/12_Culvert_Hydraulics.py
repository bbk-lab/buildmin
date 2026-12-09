from core.auth import require_login
require_login()
from core.ui import shell
shell(__file__)
import math
import pandas as pd
import streamlit as st
from core.brand import APP_CSS, actions, info_html, sign_html, signatories, table_html
from core.calcs import rational_q, manning_pipe_full

st.markdown(APP_CSS, unsafe_allow_html=True)
st.title("Culvert hydraulics (pipe culverts)")
top = st.container()
with st.container(border=True):
    st.subheader("Design flow, rational method")
    a, b, c = st.columns(3)
    area = a.number_input("Catchment area (hectares)", 0.1, 100000.0, 45.0)
    runoff = b.number_input("Runoff coefficient C", 0.05, 1.0, 0.45, 0.05)
    inten = c.number_input("Rainfall intensity i (mm/h), from your local rainfall data", 1.0, 500.0, 90.0)
    q = rational_q(runoff, inten, area)
    st.metric("Design flow Q (m3/s)", f"{q:.2f}")
with st.container(border=True):
    st.subheader("Pipe and limits")
    a, b, c, d = st.columns(4)
    n = a.number_input("Manning n", 0.008, 0.05, 0.013, 0.001)
    slope = b.number_input("Culvert slope %", 0.1, 20.0, 2.0, 0.1) / 100
    use = c.number_input("Allowed use of full capacity %", 10.0, 100.0, 80.0, 5.0) / 100
    maxb = d.number_input("Maximum barrels", 1, 6, 3)
    a, b = st.columns(2)
    vmin = a.number_input("Minimum velocity (m/s)", 0.0, 5.0, 0.6, 0.1)
    vmax = b.number_input("Maximum velocity (m/s)", 1.0, 10.0, 4.0, 0.5)
    st.caption("Velocity limits and capacity use are your project's values. Check them against your design standard.")
rows = []
for dia in (0.6, 0.75, 0.9, 1.2, 1.5, 1.8):
    cap, v = manning_pipe_full(dia, n, slope)
    nb = math.ceil(q / (cap * use))
    ok = nb <= maxb and vmin <= v <= vmax
    rows.append({"Diameter (mm)": int(dia * 1000), "Full flow (m3/s)": round(cap, 2), "Velocity (m/s)": round(v, 2),
                 "Barrels needed": nb, "Status": "Pass" if ok else "Fail"})
res = pd.DataFrame(rows)
st.dataframe(res, hide_index=True)
good = res[res["Status"] == "Pass"]
if len(good):
    r0 = good.iloc[0]
    msg = f"Smallest option that passes: {int(r0['Barrels needed'])} barrel(s) of {int(r0['Diameter (mm)'])} mm."
    st.success(msg)
else:
    msg = "No pipe size passes with these limits. Increase barrels, change the slope, or consider a box culvert."
    st.error(msg)
st.caption("Full-flow Manning capacity only. Headwater depth, inlet control and outlet protection are checked separately.")

names = signatories()
info = {"Catchment area (ha)": area, "Runoff coefficient C": runoff, "Intensity (mm/h)": inten, "Design flow Q (m3/s)": f"{q:.2f}",
        "Manning n": n, "Slope %": slope * 100, "Capacity use limit %": use * 100, "Velocity limits (m/s)": f"{vmin} to {vmax}"}
body = info_html(info, "Design basis") + "<h2>Pipe options</h2>" + table_html(res) + f"<h2>Result</h2><p>{msg}</p>" + sign_html(names)
actions(top, "Culvert Hydraulic Check", body, "culvert_check")
