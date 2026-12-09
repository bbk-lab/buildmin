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
    MATERIAL_CATEGORIES,
    bar_comparison_svg,
    compute_material_impact,
    compute_material_prices,
    default_material_history,
    default_material_prices,
    safe_page_link,
    trend_line_svg,
)

st.markdown(APP_CSS, unsafe_allow_html=True)
st.title("Material price tracker")
st.caption("Track market rates, delivery/landed costs, threshold alerts, historical trends, and contract escalation impact.")
top = st.container()

ss = st.session_state
ss.setdefault("mat_price_df", default_material_prices())
ss.setdefault("mat_price_df_ver", 0)
ss.setdefault("mat_hist_df", default_material_history())
ss.setdefault("mat_hist_df_ver", 0)

with st.container(border=True):
    c1, c2, c3 = st.columns(3)
    project = c1.text_input("Project", "")
    market_region = c2.text_input("Primary market / district", "Kathmandu Valley")
    as_of = c3.date_input("Tracking date", date.today())

with st.expander("Import material quotations (CSV or Excel)"):
    up = st.file_uploader("Upload quotation sheet (columns: Material, Category, Unit, Base Rate (NPR), Current Rate (NPR), Transport (NPR))", type=["csv", "xlsx", "xls"], key="mat_upload")
    if up is not None:
        try:
            imp = pd.read_csv(up) if up.name.lower().endswith(".csv") else pd.read_excel(up)
            req = {"Material", "Current Rate (NPR)"}
            if not req.issubset(set(imp.columns)):
                st.error(f"Uploaded file must include at least columns: {', '.join(sorted(req))}")
            else:
                if "Date" not in imp.columns:
                    imp["Date"] = as_of
                else:
                    imp["Date"] = pd.to_datetime(imp["Date"], errors="coerce").dt.date.fillna(as_of)
                for col, default in [
                    ("Category", "Cement & Concrete"),
                    ("Unit", "unit"),
                    ("Location", market_region),
                    ("Supplier", ""),
                    ("Base Rate (NPR)", imp["Current Rate (NPR)"]),
                    ("Transport (NPR)", 0.0),
                    ("Alert Threshold (%)", 10.0),
                    ("Remarks", ""),
                ]:
                    if col not in imp.columns:
                        imp[col] = default
                cols_order = ["Date", "Material", "Category", "Unit", "Location", "Supplier", "Base Rate (NPR)", "Current Rate (NPR)", "Transport (NPR)", "Alert Threshold (%)", "Remarks"]
                imp = imp[cols_order]
                a_btn, b_btn = st.columns(2)
                if a_btn.button("Replace current register", key="mat_imp_replace"):
                    ss["mat_price_df"] = imp
                    ss["mat_price_df_ver"] += 1
                    st.rerun()
                if b_btn.button("Append to current register", key="mat_imp_append"):
                    ss["mat_price_df"] = pd.concat([ss["mat_price_df"], imp], ignore_index=True)
                    ss["mat_price_df_ver"] += 1
                    st.rerun()
        except Exception as exc:
            st.error(f"Could not read file: {exc}")

st.subheader("1. Market price register")
edited = st.data_editor(
    ss["mat_price_df"],
    num_rows="dynamic",
    width="stretch",
    key=f"mat_price_ed_{ss['mat_price_df_ver']}",
    column_config={
        "Date": st.column_config.DateColumn(),
        "Category": st.column_config.SelectboxColumn(options=MATERIAL_CATEGORIES, required=True),
        "Base Rate (NPR)": st.column_config.NumberColumn(min_value=0.0, format="%.2f"),
        "Current Rate (NPR)": st.column_config.NumberColumn(min_value=0.0, format="%.2f"),
        "Transport (NPR)": st.column_config.NumberColumn(min_value=0.0, format="%.2f"),
        "Alert Threshold (%)": st.column_config.NumberColumn(min_value=0.0, max_value=100.0, format="%.1f"),
    },
)
save_load("material_prices", "mat_price_df", edited, ver_key="mat_price_df_ver", date_cols=("Date",))

priced = compute_material_prices(edited)
if priced.empty:
    st.warning("Enter at least one material row to compute price analytics.")
    st.stop()

# Filters
f1, f2, f3 = st.columns(3)
cats = sorted(priced["Category"].dropna().astype(str).unique().tolist())
sel_cats = f1.multiselect("Filter by category", cats, default=cats)
locs = sorted(priced["Location"].dropna().astype(str).unique().tolist())
sel_locs = f2.multiselect("Filter by location", locs, default=locs)
statuses = ["All", "Spike Alert", "Normal", "Price Drop"]
sel_status = f3.selectbox("Filter by alert status", statuses)

view = priced[
    priced["Category"].astype(str).isin(sel_cats)
    & priced["Location"].astype(str).isin(sel_locs)
].copy()
if sel_status != "All":
    view = view[view["Status"] == sel_status]

if view.empty:
    st.info("No materials match the active filters. Adjust filters above.")
    view = priced.copy()

# KPIs
alerts = int((view["Status"] == "Spike Alert").sum())
avg_var = float(view["Variance (%)"].mean()) if len(view) else 0.0
top_row = view.sort_values("Variance (%)", ascending=False).iloc[0]

m1, m2, m3, m4 = st.columns(4)
m1.metric("Tracked materials", len(view))
m2.metric("Average price change", f"{avg_var:+.2f}%")
m3.metric("Spike alerts triggered", alerts)
m4.metric("Highest increase", f"{top_row['Variance (%)']:+.1f}%", str(top_row["Material"])[:24])

if alerts:
    alert_names = ", ".join(view.loc[view["Status"] == "Spike Alert", "Material"].astype(str).tolist())
    st.warning(f"Price spike alert threshold exceeded for: {alert_names}")

display_cols = [
    "Material", "Category", "Unit", "Location", "Base Rate (NPR)",
    "Current Rate (NPR)", "Transport (NPR)", "Landed Rate (NPR)",
    "Variance (NPR)", "Variance (%)", "Status",
]
st.dataframe(view[display_cols], hide_index=True, width="stretch")

# Variance chart + Category summary
ch1, ch2 = st.columns([3, 2])
with ch1:
    st.markdown("**Price variance vs baseline (%)**")
    chart_df = view[["Material", "Variance (%)", "Status"]].copy()
    chart = (
        alt.Chart(chart_df)
        .mark_bar(cornerRadiusEnd=3)
        .encode(
            x=alt.X("Variance (%):Q", title="Variance vs Baseline (%)"),
            y=alt.Y("Material:N", sort="-x", title=""),
            color=alt.Color(
                "Status:N",
                scale=alt.Scale(
                    domain=["Spike Alert", "Normal", "Price Drop"],
                    range=["#9C2118", "#13294B", "#126B52"],
                ),
            ),
            tooltip=["Material", "Variance (%)", "Status"],
        )
        .properties(height=max(240, 26 * len(chart_df)))
    )
    st.altair_chart(chart, width="stretch")
with ch2:
    st.markdown("**Category summary**")
    cat_sum = (
        view.groupby("Category", as_index=False)
        .agg(
            Items=("Material", "count"),
            Avg_Var_Pct=("Variance (%)", "mean"),
            Alerts=("Status", lambda s: int((s == "Spike Alert").sum())),
        )
        .rename(columns={"Avg_Var_Pct": "Avg variance (%)"})
    )
    cat_sum["Avg variance (%)"] = cat_sum["Avg variance (%)"].round(2)
    st.dataframe(cat_sum, hide_index=True, width="stretch")

# Section 2: Trend History
st.divider()
st.subheader("2. Historical price trend")
hist_ed = st.data_editor(
    ss["mat_hist_df"],
    num_rows="dynamic",
    width="stretch",
    key=f"mat_hist_ed_{ss['mat_hist_df_ver']}",
    column_config={
        "Date": st.column_config.DateColumn(),
        "Rate (NPR)": st.column_config.NumberColumn(min_value=0.0, format="%.2f"),
    },
)
save_load("material_history", "mat_hist_df", hist_ed, ver_key="mat_hist_df_ver", date_cols=("Date",))

hist_clean = hist_ed.dropna(subset=["Date", "Material"]).copy()
hist_clean["Rate (NPR)"] = pd.to_numeric(hist_clean["Rate (NPR)"], errors="coerce")
hist_clean = hist_clean.dropna(subset=["Rate (NPR)"])

trend_svg = ""
if not hist_clean.empty:
    hist_clean["Date_dt"] = pd.to_datetime(hist_clean["Date"])
    all_hist_mats = sorted(hist_clean["Material"].astype(str).unique().tolist())
    sel_hist_mats = st.multiselect("Select materials to plot", all_hist_mats, default=all_hist_mats[:4])
    plot_df = hist_clean[hist_clean["Material"].astype(str).isin(sel_hist_mats)].sort_values("Date_dt")
    if not plot_df.empty:
        line = (
            alt.Chart(plot_df)
            .mark_line(point=True)
            .encode(
                x=alt.X("Date_dt:T", title="Date"),
                y=alt.Y("Rate (NPR):Q", title="Rate (NPR)", scale=alt.Scale(zero=False)),
                color=alt.Color("Material:N"),
                tooltip=["Date_dt:T", "Material", "Rate (NPR)"],
            )
            .properties(height=280)
        )
        st.altair_chart(line, width="stretch")

        # Build SVG for printable report in chronological order
        uniq_dates = (
            plot_df.sort_values("Date_dt")["Date_dt"]
            .dt.strftime("%b %y")
            .drop_duplicates()
            .tolist()
        )
        date_idx = {d_str: i for i, d_str in enumerate(uniq_dates)}
        series_map: dict[str, list[tuple[int, float]]] = {}
        for mat_name, grp in plot_df.groupby("Material"):
            grp_sorted = grp.sort_values("Date_dt")
            pts = []
            for dt_val, rate_val in zip(grp_sorted["Date_dt"], grp_sorted["Rate (NPR)"]):
                lbl = dt_val.strftime("%b %y")
                if lbl in date_idx:
                    pts.append((date_idx[lbl], float(rate_val)))
            if pts:
                series_map[str(mat_name)] = pts
        trend_svg = trend_line_svg(uniq_dates, series_map)

# Section 3: Cost Escalation Impact Simulator
st.divider()
st.subheader("3. Project basket escalation impact")
st.caption("Estimate total cost impact of current landed rates against baseline rates for key project quantities.")
mat_options = priced["Material"].astype(str).tolist()
default_basket = pd.DataFrame([
    {"Material": mat_options[0], "Quantity": 1500.0},
    {"Material": mat_options[min(2, len(mat_options) - 1)], "Quantity": 25000.0},
    {"Material": mat_options[min(4, len(mat_options) - 1)], "Quantity": 600.0},
    {"Material": mat_options[min(7, len(mat_options) - 1)], "Quantity": 12000.0},
])
basket_ed = st.data_editor(
    default_basket,
    num_rows="dynamic",
    width="stretch",
    key="mat_basket_ed",
    column_config={
        "Material": st.column_config.SelectboxColumn(options=mat_options, required=True),
        "Quantity": st.column_config.NumberColumn(min_value=0.0, format="%.2f"),
    },
)
impact = compute_material_impact(priced, basket_ed)
if not impact.empty:
    base_tot = float(impact["Base Cost (NPR)"].sum())
    curr_tot = float(impact["Current Landed Cost (NPR)"].sum())
    esc_tot = float(impact["Cost Escalation (NPR)"].sum())
    esc_pct = (esc_tot / base_tot * 100.0) if base_tot else 0.0
    k1, k2, k3 = st.columns(3)
    k1.metric("Baseline material cost", f"NPR {base_tot:,.0f}")
    k2.metric("Current landed cost", f"NPR {curr_tot:,.0f}")
    k3.metric("Net escalation", f"NPR {esc_tot:+,.0f}", f"{esc_pct:+.2f}%")
    st.dataframe(impact, hide_index=True, width="stretch")

safe_page_link("pages/2_Rate_Analysis.py", "Use updated landed rates in Rate Analysis Builder", icon="🧮")

# Exports & Printable Report
xl = BytesIO()
with pd.ExcelWriter(xl, engine="openpyxl") as writer:
    view[display_cols].to_excel(writer, sheet_name="Market Register", index=False)
    if not hist_clean.empty:
        hist_clean.drop(columns=["Date_dt"], errors="ignore").to_excel(writer, sheet_name="Price History", index=False)
    if not impact.empty:
        impact.to_excel(writer, sheet_name="Escalation Impact", index=False)

st.download_button("Download market register (CSV)", view[display_cols].to_csv(index=False), "material_prices.csv")

names = signatories()
var_svg = bar_comparison_svg(
    view["Material"].astype(str).tolist(),
    view["Variance (%)"].astype(float).tolist(),
    title="Price variance vs baseline (%)",
    unit="%",
)
info = {
    "Project": project,
    "Market / District": market_region,
    "Tracking Date": as_of.strftime("%d %b %Y"),
    "Tracked Materials": len(view),
    "Avg Variance": f"{avg_var:+.2f}%",
    "Spike Alerts": alerts,
}
body = (
    info_html(info)
    + "<h2>Market price register</h2>"
    + table_html(view[display_cols])
    + "<h2>Price variance chart</h2>"
    + var_svg
    + ("<h2>Historical price trend</h2>" + trend_svg if trend_svg else "")
    + ("<h2>Project basket escalation impact</h2>" + table_html(impact) if not impact.empty else "")
    + sign_html(names)
)
actions(
    top,
    "Material Price Tracker Report",
    body,
    "material_price_tracker",
    extra=("Download workbook (Excel)", xl.getvalue(), "material_price_tracker.xlsx"),
)
