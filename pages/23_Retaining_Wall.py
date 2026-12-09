from core.auth import require_login

require_login()
from core.ui import shell
shell(__file__)

import math
from datetime import date
from io import BytesIO
import pandas as pd
import streamlit as st

from core.brand import actions, info_html, show_html, sign_html, signatories, table_html
from core.design import design_retaining_wall, retaining_wall_svg

st.title("Retaining wall stability & design")
st.caption("Rankine earth pressure stability checks (overturning, sliding, middle-third eccentricity, and bearing capacity) for cantilever RCC and gravity walls.")
top = st.container()

with st.container(border=True):
    a1, a2, a3, a4 = st.columns(4)
    project = a1.text_input("Project", "")
    location = a2.text_input("Location / Chainage", "CH 1+450 RHS")
    wall_type = a3.selectbox("Wall type", ["Cantilever RCC", "Gravity / Stone Masonry"])
    gamma_w = a4.number_input("Wall unit weight (kN/m3)", 18.0, 26.0, 25.0 if wall_type == "Cantilever RCC" else 22.0, 0.5)

    st.subheader("1. Wall geometry (m)")
    g1, g2, g3, g4, g5, g6 = st.columns(6)
    H_m = g1.number_input("Stem height H (m)", 1.0, 12.0, 4.5, 0.25)
    t_top = g2.number_input("Top width (m)", 0.2, 2.0, 0.25 if wall_type == "Cantilever RCC" else 0.60, 0.05)
    t_base = g3.number_input("Stem base width (m)", 0.2, 5.0, 0.45 if wall_type == "Cantilever RCC" else 2.20, 0.05)
    t_slab = g4.number_input("Base slab thick (m)", 0.0, 1.5, 0.45 if wall_type == "Cantilever RCC" else 0.0, 0.05)
    toe_m = g5.number_input("Toe proj. (m)", 0.0, 4.0, 0.85 if wall_type == "Cantilever RCC" else 0.0, 0.05)
    heel_m = g6.number_input("Heel proj. (m)", 0.0, 6.0, 1.90 if wall_type == "Cantilever RCC" else 0.0, 0.05)

with st.container(border=True):
    st.subheader("2. Backfill, foundation soil & safety targets")
    s1, s2, s3, s4 = st.columns(4)
    gamma_soil = s1.number_input("Backfill unit weight (kN/m3)", 14.0, 22.0, 18.5, 0.5)
    phi_deg = s2.number_input("Backfill friction angle phi (deg)", 20.0, 45.0, 32.0, 1.0)
    beta_deg = s3.number_input("Backfill slope beta (deg)", 0.0, 30.0, 0.0, 1.0)
    surcharge = s4.number_input("Surface surcharge q (kPa)", 0.0, 50.0, 10.0, 1.0)

    s5, s6, s7, s8 = st.columns(4)
    mu_base = s5.number_input("Base friction coeff. mu", 0.25, 0.80, 0.50, 0.02)
    sbc_kpa = s6.number_input("Allowable bearing SBC (kPa)", 50.0, 800.0, 200.0, 10.0)
    fos_ot_req = s7.number_input("Required FOS overturning", 1.2, 3.0, 2.0, 0.1)
    fos_sl_req = s8.number_input("Required FOS sliding", 1.2, 2.5, 1.5, 0.1)

    p1, p2 = st.columns(2)
    inc_passive = p1.checkbox("Include passive toe resistance (conservative embedment)", value=False)
    embed_m = p2.number_input("Front embedment depth Df (m)", 0.0, 3.0, 0.8, 0.1, disabled=not inc_passive)

try:
    res = design_retaining_wall(
        wall_type, H_m, t_top, t_base, t_slab, toe_m, heel_m,
        gamma_soil, phi_deg, beta_deg, surcharge, mu_base, sbc_kpa, gamma_w,
        inc_passive, embed_m, fos_ot_req, fos_sl_req,
    )
except ValueError as exc:
    st.error(str(exc))
    st.stop()

k1, k2, k3, k4 = st.columns(4)
k1.metric("Overturning FOS", f"{res['fos_ot']:.2f}", f"Req >= {fos_ot_req:.1f} ({'Safe' if res['fos_ot_ok'] else 'Fail'})")
k2.metric("Sliding FOS", f"{res['fos_sl']:.2f}", f"Req >= {fos_sl_req:.1f} ({'Safe' if res['fos_sl_ok'] else 'Fail'})")
k3.metric("Eccentricity e", f"{res['ecc_m']:.3f} m", f"Limit +/-{res['ecc_limit_m']:.3f} m ({'Safe' if res['no_tension_ok'] else 'Tension'})")
k4.metric("Max bearing q_max", f"{res['q_max_kpa']:.1f} kPa", f"SBC {sbc_kpa:.0f} kPa ({'Safe' if res['bearing_ok'] else 'Fail'})")

if res["all_ok"]:
    st.success("All geotechnical stability checks (overturning, sliding, middle-third no-tension, and bearing) are SATISFIED.")
else:
    st.error("One or more stability checks FAILED. Increase base width (heel/toe), base friction/shear key, or verify soil SBC.")

checks_df = pd.DataFrame([
    ("Active earth pressure coeff. Ka", f"{res['ka']:.4f}", "-", "Info"),
    ("Total horizontal thrust Ph (kN/m)", f"{res['p_horiz_kn']:.2f}", "-", "Info"),
    ("Total vertical load V (kN/m)", f"{res['sum_v_kn']:.2f}", "-", "Info"),
    ("Overturning FOS (Mr / Mo)", f"{res['fos_ot']:.2f}", f">= {fos_ot_req:.2f}", "Pass" if res["fos_ot_ok"] else "Fail"),
    ("Sliding FOS (mu*V / Ph)", f"{res['fos_sl']:.2f}", f">= {fos_sl_req:.2f}", "Pass" if res["fos_sl_ok"] else "Fail"),
    ("Base eccentricity e (m)", f"{res['ecc_m']:.3f}", f"|e| <= {res['ecc_limit_m']:.3f}", "Pass" if res["no_tension_ok"] else "Fail"),
    ("Max / Min soil pressure (kPa)", f"{res['q_max_kpa']:.1f} / {res['q_min_kpa']:.1f}", f"<= {sbc_kpa:.1f}", "Pass" if res["bearing_ok"] else "Fail"),
], columns=["Stability Check", "Computed", "Target / Limit", "Status"])

comp_df = pd.DataFrame(res["components"])
svg = retaining_wall_svg(wall_type, H_m, t_top, t_base, t_slab, toe_m, heel_m, res["q_max_kpa"], res["q_min_kpa"])

c_left, c_right = st.columns([3, 2])
with c_left:
    st.subheader("3. Stability summary")
    st.dataframe(checks_df, hide_index=True, width="stretch")
    st.subheader("4. Vertical loads & stabilizing moments (about toe)")
    st.dataframe(comp_df, hide_index=True, width="stretch")
with c_right:
    st.subheader("Cross-section & bearing")
    show_html(f"<div class='bm-diag'>{svg}</div>", 320)

stem_tbl = pd.DataFrame()
if wall_type == "Cantilever RCC":
    st.divider()
    st.subheader("5. Cantilever stem structural demand (at base of stem)")
    c_f1, c_f2, c_f3 = st.columns(3)
    fck = c_f1.selectbox("Concrete fck (MPa)", [20, 25, 30, 35], index=1)
    fy = c_f2.selectbox("Steel fy (MPa)", [415, 500], index=1)
    bar_dia = c_f3.selectbox("Stem vertical bar dia (mm)", [12, 16, 20], index=1)
    mu_stem = 1.5 * res["stem_moment_knm"]
    vu_stem = 1.5 * res["stem_shear_kn"]
    d_stem = max(t_base * 1000.0 - 50.0 - bar_dia / 2.0, 100.0)
    arg = 1.0 - (4.6 * mu_stem * 1e6) / (fck * 1000.0 * d_stem ** 2)
    if arg > 0:
        ast_stem = max(0.5 * (fck / fy) * (1.0 - math.sqrt(arg)) * 1000.0 * d_stem, 0.0012 * 1000.0 * t_base * 1000.0)
        area_bar = math.pi * (bar_dia ** 2) / 4.0
        sp_stem = max(75, min(int(math.floor((1000.0 * area_bar / ast_stem) / 10.0) * 10), 300))
        stem_tbl = pd.DataFrame([
            ("Service stem moment / shear", f"{res['stem_moment_knm']:.2f} kNm/m / {res['stem_shear_kn']:.2f} kN/m"),
            ("Factored stem moment Mu / Vu", f"{mu_stem:.2f} kNm/m / {vu_stem:.2f} kN/m"),
            ("Effective depth d at stem base (mm)", f"{d_stem:.1f}"),
            ("Required main rear-face steel (mm2/m)", f"{ast_stem:.1f}"),
            ("Recommended bar spacing", f"T{bar_dia} @ {sp_stem} mm c/c"),
        ], columns=["Stem Parameter", "Value"])
        st.dataframe(stem_tbl, hide_index=True, width="stretch")
    else:
        st.error("Stem base thickness is inadequate for factored bending moment. Increase stem base thickness.")

xl = BytesIO()
with pd.ExcelWriter(xl, engine="openpyxl") as writer:
    checks_df.to_excel(writer, sheet_name="Stability Checks", index=False)
    comp_df.to_excel(writer, sheet_name="Moment Components", index=False)
    if not stem_tbl.empty:
        stem_tbl.to_excel(writer, sheet_name="Stem Design", index=False)

names = signatories()
info = {
    "Project": project,
    "Location": location,
    "Wall Type": wall_type,
    "Stem Height / Base Width": f"{H_m:.2f} m / {res['B_m']:.2f} m",
    "Soil (gamma, phi, beta)": f"{gamma_soil} kN/m3, {phi_deg} deg, {beta_deg} deg",
    "Allowable SBC": f"{sbc_kpa} kPa",
    "Date": date.today().strftime("%d %b %Y"),
}
body = (
    info_html(info, "Geotechnical & Wall Parameters")
    + "<h2>Cross-section & soil bearing diagram</h2>"
    + f"<div class='bm-diag'>{svg}</div>"
    + "<h2>Stability verification summary</h2>"
    + table_html(checks_df)
    + "<h2>Stabilizing forces & moments about toe</h2>"
    + table_html(comp_df)
    + ("<h2>Cantilever RCC stem check</h2>" + table_html(stem_tbl) if not stem_tbl.empty else "")
    + sign_html(names)
)
actions(
    top,
    "Retaining Wall Stability Report",
    body,
    "retaining_wall",
    extra=("Download calculation (Excel)", xl.getvalue(), "retaining_wall.xlsx"),
)
