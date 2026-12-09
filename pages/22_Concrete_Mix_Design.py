from core.auth import require_login

require_login()
from core.ui import shell
shell(__file__)

from datetime import date
from io import BytesIO
import altair as alt
import pandas as pd
import streamlit as st

from core.brand import actions, info_html, sign_html, signatories, table_html
from core.design import IS456_TABLE5, design_concrete_mix, mix_svg

st.title("Concrete mix design (IS 10262:2019)")
st.caption("Proportioning for normal concrete with IS 456 durability checks, admixture water reduction, and site aggregate moisture corrections.")
top = st.container()

with st.container(border=True):
    st.subheader("1. Design & durability parameters")
    a1, a2, a3, a4 = st.columns(4)
    project = a1.text_input("Project", "")
    mix_ref = a2.text_input("Mix reference", "MIX-M25-01")
    fck = a3.selectbox("Characteristic strength fck (MPa)", [15, 20, 25, 30, 35, 40, 45, 50], index=2, format_func=lambda g: f"M{g}")
    exposure = a4.selectbox("Exposure condition (IS 456 Table 5)", list(IS456_TABLE5.keys()), index=1)

    b1, b2, b3, b4 = st.columns(4)
    cement_type = b1.selectbox("Cement type", ["OPC 53 Grade", "OPC 43 Grade", "PPC (IS 1489)"])
    msa_mm = b2.selectbox("Max aggregate size MSA (mm)", [10, 20, 40], index=1)
    slump_mm = b3.number_input("Target slump (mm)", 25.0, 200.0, 100.0, 10.0)
    zone = b4.selectbox("Fine aggregate zone", ["Zone I", "Zone II", "Zone III", "Zone IV"], index=1)

    c1, c2, c3, c4 = st.columns(4)
    pumped = c1.checkbox("Pumped concrete (-10% CA vol)", value=True)
    qc = c2.selectbox("Site quality control", ["Good", "Fair"])
    custom_sd = c3.number_input("Established std dev S (0 = code)", 0.0, 10.0, 0.0, 0.5)
    batch_vol = c4.number_input("Custom mixer batch volume (m3)", 0.1, 12.0, 0.5, 0.1)

with st.container(border=True):
    st.subheader("2. Material specific gravities, admixture & field moisture")
    m1, m2, m3, m4 = st.columns(4)
    sg_c = m1.number_input("SG of cement", 2.70, 3.30, 3.15, 0.01)
    sg_fa = m2.number_input("SG of fine aggregate (SSD)", 2.20, 2.90, 2.65, 0.01)
    sg_ca = m3.number_input("SG of coarse aggregate (SSD)", 2.20, 3.00, 2.70, 0.01)
    sg_admix = m4.number_input("SG of admixture", 1.00, 1.30, 1.12, 0.01)

    n1, n2, n3, n4, n5, n6 = st.columns(6)
    admix_pct = n1.number_input("Admixture (% cement)", 0.0, 3.0, 0.8, 0.1)
    water_red = n2.number_input("Water reduction (%)", 0.0, 35.0, 18.0, 1.0)
    fa_moist = n3.number_input("Sand moisture (%)", 0.0, 12.0, 3.5, 0.5)
    fa_abs = n4.number_input("Sand absorption (%)", 0.0, 5.0, 1.0, 0.2)
    ca_moist = n5.number_input("CA moisture (%)", 0.0, 6.0, 0.5, 0.2)
    ca_abs = n6.number_input("CA absorption (%)", 0.0, 4.0, 0.5, 0.2)

try:
    res = design_concrete_mix(
        fck, exposure, cement_type, msa_mm, slump_mm, zone, pumped,
        admix_pct, water_red, sg_c, sg_fa, sg_ca, sg_admix,
        fa_moist, fa_abs, ca_moist, ca_abs, qc, custom_sd,
    )
except ValueError as exc:
    st.error(str(exc))
    st.stop()

if not res["grade_ok"]:
    st.warning(
        f"IS 456 Table 5 specifies minimum grade M{res['exposure_min_grade']} for {exposure} exposure "
        f"(selected M{fck})."
    )
if res["cement_over_450"]:
    st.warning(f"Calculated cement content ({res['cement_kg']} kg/m3) exceeds IS 456 Cl. 8.2.4.2 limit of 450 kg/m3. Increase admixture or MSA.")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Target mean strength", f"{res['target_strength']} MPa", f"S = {res['sd_used']} MPa")
k2.metric("Adopted w/c ratio", f"{res['wc_adopted']:.3f}", f"Max exposure = {res['max_wc_exposure']}")
k3.metric("Cement content", f"{res['cement_kg']:.1f} kg/m3", f"Min = {res['min_cement_exposure']} kg/m3")
k4.metric("SSD ratio (C:FA:CA)", res["ratio_str"], f"Density ~ {res['density_kg_m3']} kg/m3")

bags_per_m3 = res["cement_kg"] / 50.0
prop_df = pd.DataFrame([
    {"Ingredient": "Cement", "SSD Mass (kg/m3)": res["cement_kg"], "Site Batch (kg/m3)": res["cement_kg"], "Per 50 kg Bag (kg)": 50.0, f"Per {batch_vol:g} m3 Batch (kg)": round(res["cement_kg"] * batch_vol, 2)},
    {"Ingredient": "Water", "SSD Mass (kg/m3)": res["water_ssd_kg"], "Site Batch (kg/m3)": res["water_site_kg"], "Per 50 kg Bag (kg)": round(res["water_site_kg"] / bags_per_m3, 2), f"Per {batch_vol:g} m3 Batch (kg)": round(res["water_site_kg"] * batch_vol, 2)},
    {"Ingredient": "Fine Aggregate (Sand)", "SSD Mass (kg/m3)": res["fa_ssd_kg"], "Site Batch (kg/m3)": res["fa_site_kg"], "Per 50 kg Bag (kg)": round(res["fa_site_kg"] / bags_per_m3, 2), f"Per {batch_vol:g} m3 Batch (kg)": round(res["fa_site_kg"] * batch_vol, 2)},
    {"Ingredient": "Coarse Aggregate", "SSD Mass (kg/m3)": res["ca_ssd_kg"], "Site Batch (kg/m3)": res["ca_site_kg"], "Per 50 kg Bag (kg)": round(res["ca_site_kg"] / bags_per_m3, 2), f"Per {batch_vol:g} m3 Batch (kg)": round(res["ca_site_kg"] * batch_vol, 2)},
    {"Ingredient": "Chemical Admixture", "SSD Mass (kg/m3)": res["admix_kg"], "Site Batch (kg/m3)": res["admix_kg"], "Per 50 kg Bag (kg)": round(res["admix_kg"] / bags_per_m3, 3), f"Per {batch_vol:g} m3 Batch (kg)": round(res["admix_kg"] * batch_vol, 2)},
])
st.subheader("3. Mix proportions & site batch weights")
st.dataframe(prop_df, hide_index=True, width="stretch")

ch_df = prop_df[prop_df["Ingredient"] != "Chemical Admixture"]
chart = (
    alt.Chart(ch_df)
    .mark_bar(cornerRadiusEnd=3)
    .encode(
        x=alt.X("Site Batch (kg/m3):Q", title="Mass per m3 (kg)"),
        y=alt.Y("Ingredient:N", sort="-x", title=""),
        color=alt.Color("Ingredient:N", legend=None),
        tooltip=["Ingredient", "SSD Mass (kg/m3)", "Site Batch (kg/m3)"],
    )
    .properties(height=210)
)
st.altair_chart(chart, width="stretch")

checks_df = pd.DataFrame([
    ("IS 456 Minimum Grade Check", f"M{fck} vs M{res['exposure_min_grade']}", "Pass" if res["grade_ok"] else "Fail"),
    ("IS 456 Max w/c Ratio Check", f"{res['wc_adopted']:.3f} vs {res['max_wc_exposure']}", "Pass" if res["wc_adopted"] <= res["max_wc_exposure"] else "Fail"),
    ("IS 456 Min Cement Content", f"{res['cement_kg']} vs {res['min_cement_exposure']} kg/m3", "Pass" if res["cement_kg"] >= res["min_cement_exposure"] else "Fail"),
    ("IS 456 Max Cement Limit (450 kg/m3)", f"{res['cement_kg']} vs 450 kg/m3", "Pass" if not res["cement_over_450"] else "Fail"),
], columns=["Durability / Code Check", "Value vs Limit", "Status"])
st.subheader("4. Durability & code compliance")
st.dataframe(checks_df, hide_index=True, width="stretch")
st.info("Conduct laboratory trial mixes (adjusting water/admixture for actual slump and 7/28-day cube strength) before approving for site production.")

xl = BytesIO()
with pd.ExcelWriter(xl, engine="openpyxl") as writer:
    prop_df.to_excel(writer, sheet_name="Mix Proportions", index=False)
    checks_df.to_excel(writer, sheet_name="IS 456 Checks", index=False)

names = signatories()
info = {
    "Project": project,
    "Mix Ref.": mix_ref,
    "Concrete Grade": f"M{fck}",
    "Exposure": exposure,
    "Cement Type": cement_type,
    "MSA / Slump": f"{msa_mm} mm / {slump_mm:g} mm",
    "Target Mean Strength": f"{res['target_strength']} MPa",
    "Adopted w/c": f"{res['wc_adopted']:.3f}",
    "Date": date.today().strftime("%d %b %Y"),
}
svg = mix_svg(res["cement_kg"], res["water_ssd_kg"], res["fa_ssd_kg"], res["ca_ssd_kg"])
body = (
    info_html(info, "Mix Design Parameters")
    + "<h2>Mass breakdown per m3 (SSD)</h2>"
    + f"<div class='bm-diag'>{svg}</div>"
    + "<h2>Mix proportions & site batching weights</h2>"
    + table_html(prop_df)
    + "<h2>IS 456:2000 durability checks</h2>"
    + table_html(checks_df)
    + sign_html(names)
)
actions(
    top,
    "Concrete Mix Design Sheet (IS 10262:2019)",
    body,
    "concrete_mix_design",
    extra=("Download mix sheet (Excel)", xl.getvalue(), "concrete_mix_design.xlsx"),
)
