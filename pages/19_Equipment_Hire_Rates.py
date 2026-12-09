from core.auth import require_login
from core.store import save_load

require_login()
from core.ui import shell
shell(__file__)

from datetime import date
from io import BytesIO
import altair as alt
import pandas as pd
import streamlit as st

from core.brand import APP_CSS, actions, info_html, sign_html, signatories, table_html
from core.data_templates import (
    EQUIPMENT_CATEGORIES,
    bar_comparison_svg,
    compute_equipment_rates,
    compute_fleet_deployment,
    default_equipment_rates,
    safe_page_link,
)

st.markdown(APP_CSS, unsafe_allow_html=True)
st.title("Equipment hire rates")
st.caption("Normalize dry and wet plant hire quotes, analyze fuel/operator/maintenance build-up, compare dry vs wet, and estimate fleet deployment costs.")
top = st.container()

ss = st.session_state
ss.setdefault("eq_rate_df", default_equipment_rates())
ss.setdefault("eq_rate_df_ver", 0)

with st.container(border=True):
    c1, c2, c3, c4 = st.columns(4)
    project = c1.text_input("Project", "")
    hrs_per_day = c2.number_input("Working hours / day", 1.0, 24.0, 8.0, 0.5)
    hrs_per_month = c3.number_input("Working hours / month", 20.0, 720.0, 200.0, 10.0)
    standby_pct = c4.number_input("Standby factor (% of base)", 0.0, 100.0, 65.0, 5.0)

with st.expander("Import equipment hire sheet (CSV or Excel)"):
    up = st.file_uploader("Import equipment hire CSV or Excel", type=["csv", "xlsx", "xls"], key="eq_upload")
    if up is not None:
        try:
            imp = pd.read_csv(up) if up.name.lower().endswith(".csv") else pd.read_excel(up)
            req = {"Equipment", "Base Rate (NPR)"}
            if not req.issubset(set(imp.columns)):
                st.error(f"File must contain columns: {', '.join(sorted(req))}")
            else:
                for col, default in [
                    ("Category", "Earthmoving"),
                    ("Hire Basis", "Dry"),
                    ("Unit", "hr"),
                    ("Fuel (L/hr)", 0.0),
                    ("Fuel Price (NPR/L)", 160.0),
                    ("Operator (NPR/hr)", 0.0),
                    ("Maint (%)", 10.0),
                    ("Mobilization (NPR)", 0.0),
                    ("Output (unit/hr)", 1.0),
                    ("Output Unit", "hr"),
                    ("Remarks", ""),
                ]:
                    if col not in imp.columns:
                        imp[col] = default
                cols_order = list(default_equipment_rates().columns)
                imp = imp[cols_order]
                if st.button("Load uploaded equipment sheet", key="eq_imp_load"):
                    ss["eq_rate_df"] = imp
                    ss["eq_rate_df_ver"] += 1
                    st.rerun()
        except Exception as exc:
            st.error(f"Could not read file: {exc}")

st.subheader("1. Plant & equipment rate register")
edited = st.data_editor(
    ss["eq_rate_df"],
    num_rows="dynamic",
    width="stretch",
    key=f"eq_rate_ed_{ss['eq_rate_df_ver']}",
    column_config={
        "Category": st.column_config.SelectboxColumn(options=EQUIPMENT_CATEGORIES, required=True),
        "Hire Basis": st.column_config.SelectboxColumn(options=["Dry", "Wet"], required=True),
        "Unit": st.column_config.SelectboxColumn(options=["hr", "day", "month"], required=True),
        "Base Rate (NPR)": st.column_config.NumberColumn(min_value=0.0, format="%.2f"),
        "Fuel (L/hr)": st.column_config.NumberColumn(min_value=0.0, format="%.2f"),
        "Fuel Price (NPR/L)": st.column_config.NumberColumn(min_value=0.0, format="%.2f"),
        "Operator (NPR/hr)": st.column_config.NumberColumn(min_value=0.0, format="%.2f"),
        "Maint (%)": st.column_config.NumberColumn(min_value=0.0, max_value=100.0, format="%.1f"),
        "Mobilization (NPR)": st.column_config.NumberColumn(min_value=0.0, format="%.0f"),
        "Output (unit/hr)": st.column_config.NumberColumn(min_value=0.0, format="%.2f"),
    },
)
save_load("equipment_rates", "eq_rate_df", edited, ver_key="eq_rate_df_ver")

fc1, fc2 = st.columns([3, 1])
new_fuel = fc1.number_input("Bulk update site diesel price across table (NPR/L)", 50.0, 500.0, 160.0, 1.0)
if fc2.button("Apply diesel price", key="apply_fuel", width="stretch"):
    df_tmp = edited.copy()
    df_tmp["Fuel Price (NPR/L)"] = float(new_fuel)
    ss["eq_rate_df"] = df_tmp
    ss["eq_rate_df_ver"] += 1
    st.rerun()

rates = compute_equipment_rates(edited, hrs_per_day=hrs_per_day, hrs_per_month=hrs_per_month)
if rates.empty:
    st.warning("Enter at least one equipment row to analyze rates.")
    st.stop()

# Filters
f1, f2 = st.columns(2)
cats = sorted(rates["Category"].dropna().astype(str).unique().tolist())
sel_cats = f1.multiselect("Filter by category", cats, default=cats)
basis_opt = f2.multiselect("Filter by hire basis", ["Dry", "Wet"], default=["Dry", "Wet"])
view = rates[
    rates["Category"].astype(str).isin(sel_cats)
    & rates["Hire Basis"].astype(str).isin(basis_opt)
].copy()
if view.empty:
    st.info("No equipment matches the selected filters. Showing all items.")
    view = rates.copy()

# KPIs
k1, k2, k3, k4 = st.columns(4)
k1.metric("Equipment items", len(view))
k2.metric("Avg all-in hourly rate", f"NPR {view['All-In Hourly (NPR)'].mean():,.0f}")
k3.metric("Dry hire / Wet hire", f"{int((view['Hire Basis'] == 'Dry').sum())} / {int((view['Hire Basis'] == 'Wet').sum())}")
max_eq = view.sort_values("All-In Hourly (NPR)", ascending=False).iloc[0]
k4.metric("Highest hourly cost", f"NPR {max_eq['All-In Hourly (NPR)']:,.0f}", str(max_eq["Equipment"])[:24])

calc_cols = [
    "Equipment", "Category", "Hire Basis", "Unit", "Base Rate (NPR)",
    "Base Hourly (NPR)", "Fuel Cost (NPR/hr)", "Operator Cost (NPR/hr)",
    "Maint Cost (NPR/hr)", "All-In Hourly (NPR)", "Output (unit/hr)",
    "Output Unit", "Unit Work Cost (NPR/unit)",
]
st.dataframe(view[calc_cols], hide_index=True, width="stretch")

# Hourly cost breakdown chart
st.markdown("**All-in hourly cost build-up (NPR/hr)**")
melt = view.melt(
    id_vars=["Equipment"],
    value_vars=["Base Hourly (NPR)", "Fuel Cost (NPR/hr)", "Operator Cost (NPR/hr)", "Maint Cost (NPR/hr)"],
    var_name="Component",
    value_name="NPR/hr",
)
bar_chart = (
    alt.Chart(melt)
    .mark_bar()
    .encode(
        x=alt.X("sum(NPR/hr):Q", title="Cost (NPR/hr)"),
        y=alt.Y("Equipment:N", sort="-x", title=""),
        color=alt.Color(
            "Component:N",
            scale=alt.Scale(
                domain=["Base Hourly (NPR)", "Fuel Cost (NPR/hr)", "Operator Cost (NPR/hr)", "Maint Cost (NPR/hr)"],
                range=["#13294B", "#D97706", "#126B52", "#51627C"],
            ),
        ),
        tooltip=["Equipment", "Component", "NPR/hr"],
    )
    .properties(height=max(260, 26 * len(view)))
)
st.altair_chart(bar_chart, width="stretch")

# Section 2: Dry vs Wet Hire Breakeven Comparator
st.divider()
st.subheader("2. Dry vs. Wet hire quote comparator")
with st.container(border=True):
    eq_names = rates["Equipment"].astype(str).tolist()
    pick_eq = st.selectbox("Select equipment baseline", eq_names)
    base_row = rates[rates["Equipment"].astype(str) == pick_eq].iloc[0]
    d1, d2, d3, d4, d5 = st.columns(5)
    dry_hr = d1.number_input("Dry hire rate (NPR/hr)", 0.0, value=float(base_row["Base Hourly (NPR)"]), step=50.0)
    fuel_burn = d2.number_input("Fuel burn (L/hr)", 0.0, value=float(base_row["Fuel (L/hr)"] or 12.0), step=0.5)
    diesel_p = d3.number_input("Diesel (NPR/L)", 0.0, value=float(base_row["Fuel Price (NPR/L)"] or 160.0), step=1.0)
    op_hr = d4.number_input("Operator (NPR/hr)", 0.0, value=float(base_row["Operator (NPR/hr)"] or 300.0), step=25.0)
    wet_quote = d5.number_input("Vendor wet quote (NPR/hr)", 0.0, value=float(round(dry_hr + fuel_burn * diesel_p + op_hr + dry_hr * 0.10, 0)), step=50.0)

    dry_all_in = dry_hr + fuel_burn * diesel_p + op_hr + (dry_hr * float(base_row["Maint (%)"]) / 100.0)
    diff_hr = wet_quote - dry_all_in
    diff_mo = diff_hr * hrs_per_month
    c_a, c_b, c_c = st.columns(3)
    c_a.metric("Dry hire all-in (NPR/hr)", f"{dry_all_in:,.2f}")
    c_b.metric("Wet hire quote (NPR/hr)", f"{wet_quote:,.2f}")
    c_c.metric(
        "Monthly difference",
        f"NPR {abs(diff_mo):,.0f}",
        ("Dry hire cheaper" if diff_hr > 0 else "Wet hire cheaper") if abs(diff_hr) > 1e-6 else "Equal cost",
    )

# Section 3: Fleet Deployment & Standby Planner
st.divider()
st.subheader("3. Fleet deployment & standby cost estimator")
default_fleet = pd.DataFrame([
    {"Equipment": eq_names[0], "Nos": 2, "Working Hrs/Unit": 180.0, "Idle Hrs/Unit": 20.0, "Mob Trips": 2},
    {"Equipment": eq_names[min(3, len(eq_names) - 1)], "Nos": 1, "Working Hrs/Unit": 160.0, "Idle Hrs/Unit": 30.0, "Mob Trips": 1},
    {"Equipment": eq_names[min(6, len(eq_names) - 1)], "Nos": 4, "Working Hrs/Unit": 190.0, "Idle Hrs/Unit": 15.0, "Mob Trips": 4},
])
ss.setdefault("eq_fleet_df", default_fleet)
ss.setdefault("eq_fleet_df_ver", 0)

fleet_ed = st.data_editor(
    ss["eq_fleet_df"],
    num_rows="dynamic",
    width="stretch",
    key=f"eq_fleet_ed_{ss['eq_fleet_df_ver']}",
    column_config={
        "Equipment": st.column_config.SelectboxColumn(options=eq_names, required=True),
        "Nos": st.column_config.NumberColumn(min_value=0, step=1),
        "Working Hrs/Unit": st.column_config.NumberColumn(min_value=0.0, format="%.1f"),
        "Idle Hrs/Unit": st.column_config.NumberColumn(min_value=0.0, format="%.1f"),
        "Mob Trips": st.column_config.NumberColumn(min_value=0, step=1),
    },
)
save_load("equipment_fleet", "eq_fleet_df", fleet_ed, ver_key="eq_fleet_df_ver")

fleet_calc = compute_fleet_deployment(rates, fleet_ed, standby_pct=standby_pct)
if not fleet_calc.empty:
    tot_work = float(fleet_calc["Working Cost (NPR)"].sum())
    tot_idle = float(fleet_calc["Standby Cost (NPR)"].sum())
    tot_mob = float(fleet_calc["Mob Cost (NPR)"].sum())
    tot_fleet = float(fleet_calc["Total Cost (NPR)"].sum())
    tot_hrs = float(fleet_calc["Total Working Hrs"].sum() + fleet_calc["Total Idle Hrs"].sum())
    util = (float(fleet_calc["Total Working Hrs"].sum()) / tot_hrs * 100.0) if tot_hrs > 0 else 0.0

    f_a, f_b, f_c, f_d = st.columns(4)
    f_a.metric("Working cost", f"NPR {tot_work:,.0f}")
    f_b.metric("Standby / idle cost", f"NPR {tot_idle:,.0f}")
    f_c.metric("Mobilization cost", f"NPR {tot_mob:,.0f}")
    f_d.metric("Total fleet cost", f"NPR {tot_fleet:,.0f}", f"Utilization {util:.1f}%")
    st.dataframe(fleet_calc, hide_index=True, width="stretch")

safe_page_link("pages/2_Rate_Analysis.py", "Apply Unit Work Cost in Rate Analysis Builder", icon="🧮")

# Exports & Report
xl = BytesIO()
with pd.ExcelWriter(xl, engine="openpyxl") as writer:
    view[calc_cols].to_excel(writer, sheet_name="Equipment Rates", index=False)
    if not fleet_calc.empty:
        fleet_calc.to_excel(writer, sheet_name="Fleet Deployment", index=False)

st.download_button("Download equipment rates (CSV)", view[calc_cols].to_csv(index=False), "equipment_hire_rates.csv")

names = signatories()
rate_svg = bar_comparison_svg(
    view["Equipment"].astype(str).tolist(),
    view["All-In Hourly (NPR)"].astype(float).tolist(),
    title="All-in hourly operating rate (NPR/hr)",
    unit=" NPR",
)
info = {
    "Project": project,
    "Working Hrs / Day": hrs_per_day,
    "Working Hrs / Month": hrs_per_month,
    "Standby Factor (%)": standby_pct,
    "Report Date": date.today().strftime("%d %b %Y"),
}
body = (
    info_html(info)
    + "<h2>Equipment hire rate register</h2>"
    + table_html(view[calc_cols])
    + "<h2>All-in hourly cost comparison</h2>"
    + rate_svg
    + ("<h2>Fleet deployment cost estimate</h2>" + table_html(fleet_calc) if not fleet_calc.empty else "")
    + sign_html(names)
)
actions(
    top,
    "Equipment Hire Rate Schedule",
    body,
    "equipment_hire_rates",
    extra=("Download workbook (Excel)", xl.getvalue(), "equipment_hire_rates.xlsx"),
)
