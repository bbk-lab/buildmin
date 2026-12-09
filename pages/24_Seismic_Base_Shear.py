from core.auth import require_login
from core.store import save_load

require_login()
from core.ui import shell
shell(__file__)

from datetime import date
from io import BytesIO
import math
import altair as alt
import pandas as pd
import streamlit as st

from core.brand import actions, info_html, show_html, sign_html, signatories, table_html
from core.design import (
    IS1893_ZONES,
    NBC105_SOIL,
    compute_seismic_base_shear,
    seismic_svg,
)

st.title("Seismic base shear & lateral force distribution")
st.caption("Equivalent static lateral force analysis per IS 1893 (Part 1): 2016 and NBC 105:2020.")
top = st.container()

with st.container(border=True):
    a1, a2, a3 = st.columns(3)
    project = a1.text_input("Project", "")
    building = a2.text_input("Building / Block", "G+4 RCC Frame")
    code = a3.selectbox("Seismic design code", ["IS 1893 (Part 1): 2016", "NBC 105:2020"])

    if "IS 1893" in code:
        c1, c2, c3, c4 = st.columns(4)
        zone_lbl = c1.selectbox("Seismic zone Z", list(IS1893_ZONES.keys()), index=3)
        z_val = IS1893_ZONES[zone_lbl]
        soil_type = c2.selectbox("Soil type", ["Type I (Rock / Hard)", "Type II (Medium)", "Type III (Soft)"], index=1)
        importance = c3.number_input("Importance factor I", 1.0, 2.0, 1.2, 0.1)
        r_factor = c4.number_input("Response reduction R", 1.5, 6.0, 5.0, 0.5)
        omega_u = 1.0
    else:
        c1, c2, c3, c4 = st.columns(4)
        z_val = c1.number_input("Seismic zoning factor Z (PGA/g)", 0.15, 0.50, 0.35, 0.05)
        soil_type = c2.selectbox("Subsoil category", list(NBC105_SOIL.keys()), index=1)
        importance = c3.number_input("Importance factor I", 1.0, 1.5, 1.0, 0.25)
        r_factor = c4.number_input("Ductility factor R_mu", 1.0, 5.0, 4.0, 0.5)
        omega_u = st.number_input("Overstrength factor Omega_u (ULS)", 1.0, 2.0, 1.5, 0.1)

with st.container(border=True):
    st.subheader("1. Fundamental natural period T")
    t1, t2, t3, t4 = st.columns(4)
    sys_type = t1.selectbox(
        "Structural system",
        ["Bare RC Moment Frame (0.075 h^0.75)", "RC Frame with Masonry Infill (0.09 h / sqrt(d))", "Bare Steel Frame (0.085 h^0.75)", "Custom Period (Modal / User)"],
    )
    h_tot = t2.number_input("Total building height h (m)", 3.0, 150.0, 16.0, 0.5)
    d_base = t3.number_input("Base dimension along shaking d (m)", 4.0, 100.0, 18.0, 0.5)
    if "0.075" in sys_type:
        t_auto = 0.075 * (h_tot ** 0.75)
        if "NBC" in code:
            t_auto *= 1.25  # NBC 105 Cl. 5.1.2 1.25 amplification for bare frame period
    elif "0.09" in sys_type:
        t_auto = 0.09 * h_tot / math.sqrt(max(d_base, 1.0))
    elif "0.085" in sys_type:
        t_auto = 0.085 * (h_tot ** 0.75)
    else:
        t_auto = 0.60
    T_period = t4.number_input("Fundamental period T (s)", 0.05, 6.0, round(t_auto, 3), 0.01)

st.subheader("2. Floor heights & seismic weights (DL + % LL)")
ss = st.session_state
default_stories = pd.DataFrame([
    {"Floor": "1st Floor", "Height h_i (m)": 3.2, "Seismic Weight W_i (kN)": 2850.0},
    {"Floor": "2nd Floor", "Height h_i (m)": 6.4, "Seismic Weight W_i (kN)": 2800.0},
    {"Floor": "3rd Floor", "Height h_i (m)": 9.6, "Seismic Weight W_i (kN)": 2800.0},
    {"Floor": "4th Floor", "Height h_i (m)": 12.8, "Seismic Weight W_i (kN)": 2750.0},
    {"Floor": "Roof", "Height h_i (m)": 16.0, "Seismic Weight W_i (kN)": 2100.0},
])
ss.setdefault("seismic_stories_df", default_stories)
ss.setdefault("seismic_stories_df_ver", 0)
ed = st.data_editor(
    ss["seismic_stories_df"],
    num_rows="dynamic",
    width="stretch",
    key=f"seismic_ed_{ss['seismic_stories_df_ver']}",
    column_config={
        "Height h_i (m)": st.column_config.NumberColumn(min_value=0.1, format="%.2f"),
        "Seismic Weight W_i (kN)": st.column_config.NumberColumn(min_value=0.0, format="%.1f"),
    },
)
save_load("seismic", "seismic_stories_df", ed, ver_key="seismic_stories_df_ver")

try:
    res = compute_seismic_base_shear(code, z_val, importance, r_factor, soil_type, T_period, ed, omega_u)
except ValueError as exc:
    st.error(str(exc))
    st.stop()

k1, k2, k3, k4 = st.columns(4)
k1.metric("Spectral factor Sa/g (or Ch)", f"{res['sa_g']:.3f}", f"T = {T_period:.3f} s")
k2.metric(res["coeff_label"], f"{res['ah']:.4f}", f"{res['ah_pct']:.2f}% of W")
k3.metric("Total seismic weight W", f"{res['total_weight_kn']:,.0f} kN", f"{len(res['stories'])} levels")
k4.metric("Design base shear VB", f"{res['base_shear_kn']:,.1f} kN", f"Base M = {res['overturning_base_knm']:,.0f} kNm")

st.subheader("3. Floor lateral force & story shear distribution")
c_l, c_r = st.columns([3, 2])
c_l.dataframe(res["stories"], hide_index=True, width="stretch")
svg = seismic_svg(res["stories"])
with c_r:
    show_html(f"<div class='bm-diag'>{svg}</div>", max(230, 56 + 30 * len(res["stories"])))

ch1, ch2 = st.columns(2)
with ch1:
    spec_line = (
        alt.Chart(res["spectrum"])
        .mark_line(color="#13294B", strokeWidth=2.5)
        .encode(
            x=alt.X("T (s):Q", title="Period T (s)"),
            y=alt.Y("Sa/g or Ch(T):Q", title="Spectral Factor"),
            tooltip=["T (s)", "Sa/g or Ch(T)"],
        )
    )
    t_pt = pd.DataFrame([{"T (s)": T_period, "Sa/g or Ch(T)": res["sa_g"]}])
    pt_mark = alt.Chart(t_pt).mark_point(color="#9C2118", size=120, filled=True).encode(x="T (s):Q", y="Sa/g or Ch(T):Q")
    st.altair_chart((spec_line + pt_mark).properties(height=260, title="Design Response Spectrum"), width="stretch")
with ch2:
    q_bar = (
        alt.Chart(res["stories"])
        .mark_bar(color="#126B52", cornerRadiusEnd=3)
        .encode(
            x=alt.X("Lateral Force Q_i (kN):Q", title="Lateral Force Qi (kN)"),
            y=alt.Y("Floor:N", sort=res["stories"]["Floor"].tolist()[::-1], title=""),
            tooltip=["Floor", "Height h_i (m)", "Lateral Force Q_i (kN)", "Story Shear V_i (kN)"],
        )
        .properties(height=260, title="Story Lateral Force Profile")
    )
    st.altair_chart(q_bar, width="stretch")

xl = BytesIO()
with pd.ExcelWriter(xl, engine="openpyxl") as writer:
    res["stories"].to_excel(writer, sheet_name="Story Forces", index=False)
    res["spectrum"].to_excel(writer, sheet_name="Response Spectrum", index=False)

st.download_button("Download story forces (CSV)", res["stories"].to_csv(index=False), "seismic_story_forces.csv")

names = signatories()
info = {
    "Project": project,
    "Building": building,
    "Design Code": code,
    "Zone / Z Factor": f"{z_val}",
    "Soil Category": soil_type,
    "Importance / R": f"I={importance}, R={r_factor}" + (f", Omega={omega_u}" if "NBC" in code else ""),
    "Period T / Sa/g": f"{T_period:.3f} s / {res['sa_g']:.3f}",
    "Seismic Coeff.": f"{res['ah']:.4f} ({res['ah_pct']:.2f}%)",
    "Design Base Shear VB": f"{res['base_shear_kn']:,.1f} kN",
    "Date": date.today().strftime("%d %b %Y"),
}
body = (
    info_html(info, "Seismic Design Parameters")
    + "<h2>Lateral force & story shear elevation</h2>"
    + f"<div class='bm-diag'>{svg}</div>"
    + "<h2>Floor-by-floor distribution</h2>"
    + table_html(res["stories"])
    + sign_html(names)
)
actions(
    top,
    "Seismic Base Shear & Story Distribution",
    body,
    "seismic_base_shear",
    extra=("Download workbook (Excel)", xl.getvalue(), "seismic_base_shear.xlsx"),
)
