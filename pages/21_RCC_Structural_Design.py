from core.auth import require_login

require_login()
from core.ui import shell
shell(__file__)

from datetime import date
from io import BytesIO
import altair as alt
import pandas as pd
import streamlit as st

from core.brand import actions, info_html, show_html, sign_html, signatories, table_html
from core.design import (
    SLAB_TABLE_26,
    beam_svg,
    design_rcc_beam,
    design_rcc_column,
    design_rcc_footing,
    design_rcc_slab,
    footing_svg,
)

st.title("RCC structural design (IS 456:2000)")
st.caption("Limit state design for rectangular beams, one/two-way slabs, short columns, and isolated pad footings.")
top = st.container()

with st.container(border=True):
    p1, p2, p3 = st.columns(3)
    project = p1.text_input("Project", "")
    structure = p2.text_input("Structure / Block", "Main Building")
    fck = p3.selectbox("Concrete grade fck (N/mm2)", [20, 25, 30, 35, 40], index=1)
    p4, p5, p6 = st.columns(3)
    fy = p4.selectbox("Steel grade fy (N/mm2)", [415, 500, 550], index=1)
    designer_ref = p5.text_input("Design ref.", "STR-RCC-01")
    p6.caption("All calculations follow IS 456:2000 Limit State Method. Confirm detailing, anchorage, and seismic ductility per IS 13920.")

tab_beam, tab_slab, tab_col, tab_foot = st.tabs(["1. RCC Beam", "2. RCC Slab", "3. RCC Column", "4. Isolated Footing"])

# ------------------------------------------------------------------------------
# TAB 1: BEAM
# ------------------------------------------------------------------------------
with tab_beam:
    b1, b2, b3, b4 = st.columns(4)
    b_span = b1.number_input("Effective span L (m)", 1.0, 20.0, 5.0, 0.25)
    b_w = b2.number_input("Width b (mm)", 150.0, 1000.0, 300.0, 25.0)
    b_D = b3.number_input("Overall depth D (mm)", 200.0, 1500.0, 500.0, 25.0)
    b_cov = b4.number_input("Clear cover (mm)", 20.0, 75.0, 25.0, 5.0, key="b_cov")
    b5, b6, b7, b8 = st.columns(4)
    b_mu = b5.number_input("Factored moment Mu (kNm)", 1.0, 5000.0, 145.0, 5.0)
    b_vu = b6.number_input("Factored shear Vu (kN)", 0.0, 3000.0, 110.0, 5.0)
    b_dia = b7.selectbox("Main bar dia (mm)", [12, 16, 20, 25, 32], index=1, key="b_dia")
    b_st_dia = b8.selectbox("Stirrup dia (mm)", [8, 10, 12], index=0, key="b_st")
    b_legs = st.radio("Stirrup legs", [2, 4], horizontal=True, key="b_legs")

    try:
        beam_res = design_rcc_beam(b_span, b_w, b_D, b_cov, fck, fy, b_mu, b_vu, b_dia, b_st_dia, b_legs)
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Section type", beam_res["section_type"], f"Mu,lim = {beam_res['mu_lim_knm']} kNm")
        k2.metric("Tension steel", f"{beam_res['n_main']}-T{b_dia}", f"{beam_res['ast_prov_mm2']:.0f} mm2 (req {beam_res['ast_req_mm2']:.0f})")
        k3.metric("Shear stirrups", f"{b_legs}L-T{b_st_dia} @ {beam_res['sv_prov_mm']} mm", f"tau_v={beam_res['tau_v']} / tau_c={beam_res['tau_c']}")
        k4.metric("Section shear check", "Pass" if beam_res["shear_ok"] else "Fail", f"tau_c,max={beam_res['tau_c_max']}")

        if not beam_res["shear_ok"]:
            st.error("Nominal shear stress tau_v exceeds IS 456 Table 20 tau_c,max. Increase beam width or depth.")
        if beam_res["clear_spacing_mm"] < max(25.0, b_dia):
            st.warning(f"Clear horizontal spacing between bottom bars is {beam_res['clear_spacing_mm']} mm. Consider larger bar diameter or 2 layers.")

        c_left, c_right = st.columns([3, 2])
        beam_tbl = pd.DataFrame([
            ("Effective depth d (mm)", beam_res["d_mm"]),
            ("Limiting moment Mu,lim (kNm)", beam_res["mu_lim_knm"]),
            ("Design type", beam_res["section_type"]),
            ("Required tension steel Ast (mm2)", beam_res["ast_req_mm2"]),
            ("Provided tension steel", f"{beam_res['n_main']}-T{b_dia} ({beam_res['ast_prov_mm2']} mm2, {beam_res['pt_pct']}%)"),
            ("Compression steel Asc req (mm2)", beam_res["asc_req_mm2"]),
            ("Nominal shear tau_v (N/mm2)", beam_res["tau_v"]),
            ("Concrete shear tau_c (N/mm2)", beam_res["tau_c"]),
            ("Stirrup arrangement", f"{b_legs}-legged T{b_st_dia} @ {beam_res['sv_prov_mm']} mm c/c"),
            ("Shear section check", "Pass" if beam_res["shear_ok"] else "Fail"),
            ("Actual L/d ratio", beam_res["ld_actual"]),
        ], columns=["Parameter", "Value"]).astype({"Value": str})
        c_left.dataframe(beam_tbl, hide_index=True, width="stretch")
        b_svg = beam_svg(b_w, b_D, beam_res["n_main"], b_dia, beam_res["n_comp"], b_st_dia)
        with c_right:
            show_html(f"<div class='bm-diag'>{b_svg}</div>", 250)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

# ------------------------------------------------------------------------------
# TAB 2: SLAB
# ------------------------------------------------------------------------------
with tab_slab:
    s1, s2, s3, s4 = st.columns(4)
    s_lx = s1.number_input("Short span Lx (m)", 1.0, 12.0, 4.0, 0.1)
    s_ly = s2.number_input("Long span Ly (m)", 1.0, 20.0, 5.2, 0.1)
    s_D = s3.number_input("Slab thickness D (mm)", 100.0, 400.0, 150.0, 10.0)
    s_cov = s4.number_input("Clear cover (mm)", 15.0, 50.0, 20.0, 5.0, key="s_cov")
    s5, s6, s7, s8 = st.columns(4)
    s_edge = s5.selectbox("Edge support condition", list(SLAB_TABLE_26.keys()), index=3)
    s_fin = s6.number_input("Floor finish + partitions (kN/m2)", 0.0, 10.0, 1.5, 0.25)
    s_ll = s7.number_input("Live load (kN/m2)", 1.0, 20.0, 3.0, 0.5)
    s_dia = s8.selectbox("Bar diameter (mm)", [8, 10, 12, 16], index=1, key="s_dia")

    try:
        slab_res = design_rcc_slab(s_lx, s_ly, s_edge, s_D, s_cov, s_fin, s_ll, fck, fy, s_dia)
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Slab action", slab_res["slab_type"], f"Ly/Lx = {slab_res['ratio']}")
        k2.metric("Factored load wu", f"{slab_res['wu_kpa']} kN/m2", f"Mx+ = {slab_res['mx_pos_knm']} kNm/m")
        k3.metric("Short span steel", f"T{s_dia} @ {slab_res['spacing_x_mm']} mm", f"Ast = {slab_res['ast_x_mm2']:.0f} mm2/m")
        k4.metric("Deflection L/d", "Pass" if slab_res["deflection_ok"] else "Revise", f"Actual {slab_res['ld_actual']} vs ~{slab_res['ld_limit_est']}")

        slab_tbl = pd.DataFrame([
            ("Slab classification", f"{slab_res['slab_type']} (Ly/Lx = {slab_res['ratio']})"),
            ("Factored design load wu (kN/m2)", slab_res["wu_kpa"]),
            ("Effective depth short / long (mm)", f"{slab_res['d_short_mm']} / {slab_res['d_long_mm']}"),
            ("Short span moment + / - (kNm/m)", f"{slab_res['mx_pos_knm']} / {slab_res['mx_neg_knm']}"),
            ("Long span moment + / - (kNm/m)", f"{slab_res['my_pos_knm']} / {slab_res['my_neg_knm']}"),
            ("Minimum steel Ast,min (mm2/m)", slab_res["ast_min_mm2"]),
            ("Short span main bars", f"T{s_dia} @ {slab_res['spacing_x_mm']} mm c/c ({slab_res['ast_x_mm2']} mm2/m)"),
            ("Long span / distribution bars", f"T{s_dia} @ {slab_res['spacing_y_mm']} mm c/c ({slab_res['ast_y_mm2']} mm2/m)"),
            ("Span-to-depth deflection check", "Pass" if slab_res["deflection_ok"] else "Revise"),
        ], columns=["Parameter", "Value"]).astype({"Value": str})
        st.dataframe(slab_tbl, hide_index=True, width="stretch")
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

# ------------------------------------------------------------------------------
# TAB 3: COLUMN
# ------------------------------------------------------------------------------
with tab_col:
    c1, c2, c3, c4 = st.columns(4)
    col_b = c1.number_input("Column width b (mm)", 200.0, 1500.0, 350.0, 25.0)
    col_D = c2.number_input("Column depth D (mm)", 200.0, 1500.0, 450.0, 25.0)
    col_le = c3.number_input("Effective height Leff (m)", 1.5, 10.0, 3.2, 0.1)
    col_cov = c4.number_input("Clear cover (mm)", 25.0, 75.0, 40.0, 5.0, key="c_cov")
    c5, c6, c7, c8 = st.columns(4)
    col_pu = c5.number_input("Factored axial load Pu (kN)", 50.0, 15000.0, 1400.0, 50.0)
    col_mu = c6.number_input("Factored moment Mu (kNm)", 0.0, 3000.0, 95.0, 5.0)
    col_pt = c7.number_input("Target steel % (0.8 - 4.0)", 0.8, 4.0, 1.6, 0.2)
    col_dia = c8.selectbox("Longitudinal bar dia (mm)", [12, 16, 20, 25, 32], index=1, key="c_dia")

    col_res = design_rcc_column(col_b, col_D, col_le, col_pu, col_mu, fck, fy, col_pt, col_dia, 8, col_cov)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Column regime", "Short" if col_res["is_short"] else "Slender", f"Leff/b = {col_res['slenderness_max']}")
    k2.metric("Longitudinal steel", f"{col_res['n_bars']}-T{col_dia}", f"{col_res['pt_prov_pct']}% ({col_res['asc_prov_mm2']:.0f} mm2)")
    k3.metric("Design moment Mu,des", f"{col_res['mu_design_knm']} kNm", f"Cap = {col_res['mu_cap_knm']} kNm")
    k4.metric("Section adequacy", "Pass" if col_res["status_ok"] else "Fail", f"Ties T8 @ {col_res['tie_spacing_mm']} mm")

    if not col_res["is_short"]:
        st.warning("Slenderness ratio >= 12: additional slender-column moments per IS 456 Cl. 39.7 apply.")
    if not col_res["status_ok"]:
        st.error("Load-moment point falls outside column P-M interaction envelope or column is slender. Increase section or steel %.")

    pm_df = pd.DataFrame(col_res["pm_curve"], columns=["Moment (kNm)", "Axial Load (kN)"])
    pt_df = pd.DataFrame([{"Moment (kNm)": col_res["mu_design_knm"], "Axial Load (kN)": col_pu, "Label": "Demand (Pu, Mu)"}])
    c_l, c_r = st.columns([3, 2])
    col_tbl = pd.DataFrame([
        ("Column dimensions (mm)", f"{col_b:g} x {col_D:g}"),
        ("Slenderness max (Leff/dim)", f"{col_res['slenderness_max']} ({'Short' if col_res['is_short'] else 'Slender'})"),
        ("Min eccentricity emin (mm)", col_res["emin_mm"]),
        ("Design moment Mu,des (kNm)", col_res["mu_design_knm"]),
        ("Longitudinal bars", f"{col_res['n_bars']}-T{col_dia} ({col_res['pt_prov_pct']}%)"),
        ("Pure axial capacity Puz (kN)", col_res["puz_kn"]),
        ("Uniaxial moment capacity at Pu (kNm)", col_res["mu_cap_knm"]),
        ("Lateral ties", f"T8 @ {col_res['tie_spacing_mm']} mm c/c"),
        ("Overall status", "Pass" if col_res["status_ok"] else "Fail"),
    ], columns=["Parameter", "Value"]) .astype({"Value": str})
    c_l.dataframe(col_tbl, hide_index=True, width="stretch")
    with c_r:
        pm_line = alt.Chart(pm_df).mark_line(color="#13294B", strokeWidth=2.5).encode(
            x=alt.X("Moment (kNm):Q"),
            y=alt.Y("Axial Load (kN):Q"),
        )
        demand_pt = alt.Chart(pt_df).mark_point(color="#9C2118", size=120, filled=True).encode(
            x="Moment (kNm):Q",
            y="Axial Load (kN):Q",
            tooltip=["Label", "Moment (kNm)", "Axial Load (kN)"],
        )
        st.altair_chart((pm_line + demand_pt).properties(height=270, title="P-M Interaction Envelope"), width="stretch")

# ------------------------------------------------------------------------------
# TAB 4: FOOTING
# ------------------------------------------------------------------------------
with tab_foot:
    ft1, ft2, ft3, ft4 = st.columns(4)
    f_p = ft1.number_input("Service axial load P (kN)", 50.0, 10000.0, 950.0, 25.0)
    f_m = ft2.number_input("Service moment M (kNm)", 0.0, 1500.0, 45.0, 5.0)
    f_sbc = ft3.number_input("Safe bearing capacity SBC (kPa)", 50.0, 1000.0, 180.0, 10.0)
    f_D = ft4.number_input("Footing depth D (mm)", 250.0, 1500.0, 550.0, 25.0)
    ft5, ft6, ft7, ft8 = st.columns(4)
    f_cx = ft5.number_input("Column cx (mm)", 200.0, 1200.0, 350.0, 25.0)
    f_cy = ft6.number_input("Column cy (mm)", 200.0, 1200.0, 450.0, 25.0)
    f_cov = ft7.number_input("Clear cover (mm)", 40.0, 75.0, 50.0, 5.0, key="f_cov")
    f_dia = ft8.selectbox("Footing bar dia (mm)", [10, 12, 16, 20], index=1, key="f_dia")

    try:
        ft_res = design_rcc_footing(f_p, f_m, f_sbc, f_cx, f_cy, f_D, f_cov, fck, fy, f_dia)
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Footing plan size", f"{ft_res['L_m']} x {ft_res['B_m']} m", f"Area = {ft_res['area_m2']} m2")
        k2.metric("Bearing pressure", "Pass" if ft_res["bearing_ok"] else "Fail", f"q_max={ft_res['q_max_kpa']} / SBC={f_sbc}")
        k3.metric("One-way / Punching shear", "Pass" if (ft_res["one_way_ok"] and ft_res["two_way_ok"]) else "Fail", f"tv2={ft_res['tau_v2']} <= {ft_res['tau_c_punch']}")
        k4.metric("Flexural mesh", f"T{f_dia} @ {min(ft_res['spacing_x_mm'], ft_res['spacing_y_mm'])} mm", "Both ways")

        c_l, c_r = st.columns([3, 2])
        ft_tbl = pd.DataFrame([
            ("Footing size L x B x D", f"{ft_res['L_m']} m x {ft_res['B_m']} m x {f_D:g} mm"),
            ("Max / Min soil pressure (kPa)", f"{ft_res['q_max_kpa']} / {ft_res['q_min_kpa']} (SBC {f_sbc})"),
            ("Bearing & no-tension check", "Pass" if ft_res["bearing_ok"] else "Fail"),
            ("Moment at column face X / Y (kNm/m)", f"{ft_res['mu_x_knm']} / {ft_res['mu_y_knm']}"),
            ("Steel along L / B", f"T{f_dia} @ {ft_res['spacing_x_mm']} mm / T{f_dia} @ {ft_res['spacing_y_mm']} mm"),
            ("One-way shear tau_v1 vs tau_c", f"{ft_res['tau_v1']} vs {ft_res['tau_c']} ({'Pass' if ft_res['one_way_ok'] else 'Fail'})"),
            ("Two-way punching tau_v2 vs ks*tau_c", f"{ft_res['tau_v2']} vs {ft_res['tau_c_punch']} ({'Pass' if ft_res['two_way_ok'] else 'Fail'})"),
        ], columns=["Parameter", "Value"]).astype({"Value": str})
        c_l.dataframe(ft_tbl, hide_index=True, width="stretch")
        f_svg = footing_svg(ft_res["B_m"], ft_res["L_m"], f_cx, f_cy, f_D)
        with c_r:
            show_html(f"<div class='bm-diag'>{f_svg}</div>", 250)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

# Export & Unified Printable PDF Report
xl = BytesIO()
with pd.ExcelWriter(xl, engine="openpyxl") as writer:
    beam_tbl.to_excel(writer, sheet_name="Beam Design", index=False)
    slab_tbl.to_excel(writer, sheet_name="Slab Design", index=False)
    col_tbl.to_excel(writer, sheet_name="Column Design", index=False)
    ft_tbl.to_excel(writer, sheet_name="Footing Design", index=False)

names = signatories()
info = {
    "Project": project,
    "Structure": structure,
    "Design Ref.": designer_ref,
    "Concrete / Steel": f"M{fck} / Fe{fy}",
    "Design Code": "IS 456:2000 (Limit State)",
    "Date": date.today().strftime("%d %b %Y"),
}
body = (
    info_html(info, "Design Basis")
    + "<h2>1. RCC Beam Design</h2>"
    + table_html(beam_tbl)
    + f"<div class='bm-diag'>{b_svg}</div>"
    + "<h2>2. RCC Slab Design</h2>"
    + table_html(slab_tbl)
    + "<h2>3. RCC Column Design</h2>"
    + table_html(col_tbl)
    + "<h2>4. Isolated Pad Footing Design</h2>"
    + table_html(ft_tbl)
    + f"<div class='bm-diag'>{f_svg}</div>"
    + sign_html(names)
)
actions(
    top,
    "RCC Structural Design Calculation Sheet",
    body,
    "rcc_structural_design",
    extra=("Download summary (Excel)", xl.getvalue(), "rcc_structural_design.xlsx"),
)
