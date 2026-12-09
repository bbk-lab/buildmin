import math
import os
from datetime import date
import pandas as pd
import streamlit as st

st.set_page_config(page_title="BuildMinAI", page_icon="assets/logo.png" if os.path.exists("assets/logo.png") else "🏗️", layout="wide")
from core.auth import require_login
from core.brand import info_html, sign_html, signatories, table_html
from core.green_calc import fmt_ch, min_curve_length, ssd, superelevation, vertical_curve
from core.green_ui import footer, publish

require_login()
from core.ui import shell
shell(__file__)
st.title("Vertical Curve and Superelevation")
st.caption("Parabolic vertical curve | Sight distance check | Superelevation and runoff length")
top = st.container()
st.divider()
body = []
t1, t2 = st.tabs(["Vertical curve", "Superelevation"])

with t1:
    st.subheader("Geometry")
    a, b, c, d = st.columns(4)
    pvi_ch = a.number_input("PVI chainage (m)", value=1000.0, step=10.0, format="%.3f", help="Chainage in metres: 0+900 = 900")
    pvi_rl = b.number_input("PVI level, RL (m)", value=100.0, step=0.1, format="%.3f")
    g1 = c.number_input("Entering grade g1 (%)", value=3.0, step=0.1, format="%.3f")
    g2 = d.number_input("Leaving grade g2 (%)", value=-2.0, step=0.1, format="%.3f")
    A = g2 - g1
    kind = "crest" if A < 0 else "sag"
    with st.expander("Sight distance inputs", expanded=True):
        s1, s2, s3, s4 = st.columns(4)
        V = s1.number_input("Design speed V (km/h)", 10.0, 200.0, 60.0, 5.0)
        tr = s2.number_input("Reaction time (s)", 0.5, 5.0, 2.5, 0.1)
        fr = s3.number_input("Friction coefficient f", 0.1, 0.8, 0.35, 0.01, help="Take f from your design standard for this speed.")
        step = s4.selectbox("Table interval (m)", [5, 10, 20], index=1)
        h1, h2, hh, al = st.columns(4)
        eye = h1.number_input("Eye height (m)", 0.5, 3.0, 1.2, 0.05)
        obj = h2.number_input("Object height (m)", 0.0, 1.0, 0.15, 0.05)
        head = hh.number_input("Headlight height (m)", 0.3, 1.5, 0.75, 0.05)
        ang = al.number_input("Headlight beam angle (deg)", 0.0, 5.0, 1.0, 0.1)
    if A == 0:
        st.warning("The two grades are equal, so no vertical curve is needed.")
    else:
        S = ssd(V, tr, fr)
        lmin = min_curve_length(A, S, kind, eye, obj, head, ang)
        mode = st.radio("Curve length", ["Enter manually", "Use the minimum for sight distance (rounded up to 10 m)"], horizontal=True)
        if mode == "Enter manually":
            L = st.number_input("Curve length L (m)", 10.0, 2000.0, 200.0, 10.0)
        else:
            L = max(10.0, math.ceil(lmin / 10) * 10)
            st.info(f"Using L = {L:.0f} m")
        cv = vertical_curve(pvi_ch, pvi_rl, g1, g2, L, step)
        m = st.columns(4)
        m[0].metric("Curve type", cv["kind"].capitalize())
        m[1].metric("Grade difference A", f"{abs(A):.2f} %")
        m[2].metric("K value (L / A)", f"{cv['K']:.1f} m per %")
        m[3].metric("External distance E", f"{cv['E']:.3f} m")
        m = st.columns(4)
        m[0].metric("PVC", fmt_ch(cv["pvc"]), f"RL {cv['rl_pvc']:.3f}", delta_color="off")
        m[1].metric("PVT", fmt_ch(cv["pvt"]), f"RL {cv['rl_pvt']:.3f}", delta_color="off")
        m[2].metric("Stopping sight distance", f"{S:.1f} m")
        m[3].metric("Minimum length for SSD", f"{lmin:.1f} m")
        if L >= lmin:
            st.success(f"Provided length {L:.0f} m meets the sight distance requirement ({lmin:.1f} m).")
        else:
            st.error(f"Provided length {L:.0f} m is less than the {lmin:.1f} m needed for stopping sight distance.")
        if cv["tp"]:
            st.info(f"{'Highest' if kind == 'crest' else 'Lowest'} point at chainage {fmt_ch(cv['tp'][0])}, RL {cv['tp'][1]:.3f} m (drainage: check the minimum grade there).")
        tbl = cv["table"]
        st.line_chart(tbl.set_index("Chainage (m)")[["Curve RL", "Tangent RL"]])
        st.dataframe(tbl.drop(columns=["Chainage (m)"]), hide_index=True, width="stretch")
        rows = pd.DataFrame({"Item": ["PVI chainage / RL", "Grades g1 / g2", "Curve type, A", "Length L, K value", "PVC chainage / RL", "PVT chainage / RL",
                                      "External distance E", "SSD, minimum length", "Sight distance check"],
                             "Value": [f"{fmt_ch(pvi_ch)} / {pvi_rl:.3f}", f"{g1:+.2f} % / {g2:+.2f} %", f"{kind}, {abs(A):.2f} %", f"{L:.1f} m, {cv['K']:.1f}",
                                       f"{fmt_ch(cv['pvc'])} / {cv['rl_pvc']:.3f}", f"{fmt_ch(cv['pvt'])} / {cv['rl_pvt']:.3f}", f"{cv['E']:.3f} m",
                                       f"{S:.1f} m, {lmin:.1f} m", "Satisfactory" if L >= lmin else "NOT satisfactory"]})
        body.append("<h2>Vertical curve</h2>" + table_html(rows) + "<h2>Curve stations</h2>" + table_html(tbl.drop(columns=["Chainage (m)"])))

with t2:
    st.subheader("Superelevation")
    a, b, c, d = st.columns(4)
    V2 = a.number_input("Design speed (km/h)", 10.0, 200.0, 60.0, 5.0, key="se_v")
    R = b.number_input("Curve radius R (m)", 20.0, 5000.0, 150.0, 10.0)
    emax = c.number_input("Maximum superelevation (%)", 1.0, 15.0, 7.0, 0.5, help="Take from your design standard and terrain.") / 100
    fmax = d.number_input("Maximum side friction", 0.05, 0.4, 0.15, 0.01)
    a, b, c = st.columns(3)
    width = a.number_input("Carriageway width (m)", 3.0, 30.0, 7.0, 0.5)
    camber = b.number_input("Normal camber (%)", 0.0, 6.0, 2.5, 0.5) / 100
    rel = c.number_input("Relative edge gradient: 1 in", 50.0, 500.0, 150.0, 10.0, help="Maximum rate of edge-line change allowed by your standard.")
    se = superelevation(V2, R, emax, fmax, width, camber, rel)
    m = st.columns(4)
    m[0].metric("Required e = V²/225R", f"{se['e_req'] * 100:.2f} %")
    m[1].metric("Superelevation provided", f"{se['e_prov'] * 100:.2f} %")
    m[2].metric("Side friction needed", f"{se['f_req']:.3f}")
    m[3].metric("Runoff length", f"{se['runoff']:.1f} m")
    if se["capped"]:
        st.warning("Required superelevation exceeds the maximum, so it was capped and the extra is taken by friction.")
    if se["f_ok"]:
        st.success(f"Friction demand {se['f_req']:.3f} is within the limit {fmax:.2f}. Minimum radius for this speed: {se['r_min']:.1f} m.")
    else:
        st.error(f"Friction demand {se['f_req']:.3f} exceeds {fmax:.2f}. Increase the radius to at least {se['r_min']:.1f} m or reduce the design speed.")
    st.caption("Runoff length assumes the carriageway rotates about the centreline, from normal camber to full superelevation.")
    rows = pd.DataFrame({"Item": ["Design speed", "Radius", "Required e", "Provided e", "Friction needed / limit", "Minimum radius", "Runoff length (1 in %g)" % rel],
                         "Value": [f"{V2:g} km/h", f"{R:g} m", f"{se['e_req'] * 100:.2f} %", f"{se['e_prov'] * 100:.2f} %",
                                   f"{se['f_req']:.3f} / {fmax:.2f}", f"{se['r_min']:.1f} m", f"{se['runoff']:.1f} m"]})
    body.append("<h2>Superelevation</h2>" + table_html(rows))

project = st.text_input("Project / road name (for the report)", "")
publish(top, "Vertical Curve and Superelevation Report",
        info_html({"Project": project, "Report date": date.today().strftime("%d %b %Y")}) + "".join(body) + sign_html(signatories()), "vertical_curve")
footer()