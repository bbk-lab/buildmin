import os
from datetime import date

import pandas as pd
import streamlit as st

st.set_page_config(page_title="BuildMinAI", page_icon="assets/logo.png" if os.path.exists("assets/logo.png") else "🏗️", layout="wide")
from core.auth import require_login
from core.brand import info_html, sign_html, signatories, table_html
from core.green_calc import (DIA_OPTIONS, STOCK_COLS, bbs_by_dia, bbs_member_calc, bbs_sample, cement_lines, cement_recon, cement_sample,
                             mix_library_default, quick_bbs_sample, steel_combine, steel_recon, stock_sample)
from core.green_ui import footer, publish, xlsx_bytes

require_login()
from core.ui import shell
shell(__file__)
ss = st.session_state
NAN = float("nan")


# ============================================================ helpers
def to_num(s):
    return pd.to_numeric(s, errors="coerce")


def dia_txt(d):
    return f"{d:g}"


def add_total(df, label_col, sum_cols, extra=None):
    """Append a Total row. Columns that are not summed stay blank."""
    row = {c: NAN for c in df.columns}
    row[label_col] = "Total"
    row.update({c: df[c].sum() for c in sum_cols})
    row.update(extra or {})
    out = df.reset_index(drop=True).copy()
    out.loc[len(out)] = [row[c] for c in out.columns]
    return out


def fmt_table(df, decimals=None, default=1):
    """Turn numbers into formatted text for the printed report."""
    decimals = decimals or {}
    out = df.copy()
    for c in out.columns:
        if pd.api.types.is_numeric_dtype(out[c]):
            d = decimals.get(c, default)
            out[c] = out[c].map(lambda v, d=d: "" if pd.isna(v) else f"{v:,.{d}f}")
    return out.fillna("")


def num_cfg(df, fmts, default="%.1f"):
    """Column formats for st.dataframe."""
    return {c: st.column_config.NumberColumn(c, format=fmts.get(c, default)) for c in df.columns if pd.api.types.is_numeric_dtype(df[c])}


def status_icon(status):
    for key, icon in (("Within", "✅"), ("Excess", "🔴"), ("Under", "🟡")):
        if status.startswith(key):
            return icon
    return "⚠️"


def sync_stock(dias):
    """Button callback: add a stock row for every diameter used in the BBS."""
    cur = ss.get("stl_stock_latest", ss["stl_stock"]).copy()
    cur = cur[to_num(cur["Dia (mm)"]).notna()]
    have = set(to_num(cur["Dia (mm)"]))
    add = pd.DataFrame([[dia_txt(d), 0.0, 0.0, 0.0, 0.0] for d in dias if d not in have], columns=STOCK_COLS)
    ss["stl_stock"] = pd.concat([cur, add], ignore_index=True) if len(add) else cur.reset_index(drop=True)
    ss["stl_stock_v"] += 1


# ============================================================ page
st.title("Cement and Steel Reconciliation")
st.caption("Theoretical requirement from work done vs actual stock consumed | Wastage allowance | Excess and under-consumption flags")
top = st.container()
st.divider()
a, b = st.columns(2)
project = a.text_input("Project name (for the report)", "")
period = b.text_input("Period (e.g. November 2026)", "")
under = st.number_input("Flag under-consumption below theoretical by (%)", 0.0, 50.0, 5.0, 1.0, help="Using far less than the theory can mean missing records or weak mixes.")
t1, t2 = st.tabs(["Cement", "Steel"])
body = ""
sheets = {}

# ------------------------------------------------------------ cement
with t1:
    st.info("Cement per m³ is filled in automatically from the mix library. Pick a mix and enter the quantity. "
            "Use the override column only when your approved mix design is different.")
    if "cem_lib" not in ss:
        ss["cem_lib"] = mix_library_default()
    with st.expander("Mix library: cement per m³ (editable)"):
        st.warning("Nominal mixes are calculated from the mix proportion (dry volume method, cement density 1440 kg/m³). "
                   "M25 and above are indicative design-mix figures. Replace them with the values from your approved mix designs.")
        lib = st.data_editor(
            ss["cem_lib"], key="cem_lib_ed", num_rows="dynamic", hide_index=True, width="stretch",
            column_config={
                "Mix / Grade": st.column_config.TextColumn("Mix / Grade"),
                "Basis": st.column_config.TextColumn("Basis"),
                "Cement (kg/m3)": st.column_config.NumberColumn("Cement (kg/m³)", min_value=0.0, step=1.0, format="%.0f"),
            },
        )
    mix_names = [str(m) for m in lib["Mix / Grade"].dropna() if str(m).strip()]

    c = st.columns(3)
    waste = c[0].number_input("Allowed wastage (%)", 0.0, 20.0, 3.0, 0.5, key="cem_waste")
    bag = c[1].number_input("Bag weight (kg)", 1.0, 100.0, 50.0, 1.0, key="cem_bag", help="Standard cement bag is 50 kg.")

    st.markdown("**1. Work done**")
    st.caption("For masonry and plaster, enter the mortar volume in m³.")
    if "cem_works" not in ss or "Mix / Grade" not in ss["cem_works"].columns:
        ss["cem_works"] = cement_sample()
    works = st.data_editor(
        ss["cem_works"], key="cem_works_ed", num_rows="dynamic", hide_index=True, width="stretch",
        column_config={
            "Work item": st.column_config.TextColumn("Work item", width="large"),
            "Mix / Grade": st.column_config.SelectboxColumn("Mix / Grade", options=mix_names or ["-"]),
            "Quantity (m3)": st.column_config.NumberColumn("Quantity (m³)", min_value=0.0, step=0.5, format="%.2f"),
            "Cement (kg/m3)": st.column_config.NumberColumn("Override kg/m³ (optional)", min_value=0.0, step=1.0, format="%.0f",
                                                            help="Leave blank to use the mix library value."),
        },
    )
    calc = cement_lines(works, lib, bag)
    need = calc[(calc["Quantity (m3)"] > 0) & (calc["Cement (kg/m3)"] <= 0)]
    if not need.empty:
        st.warning("No cement per m³ for: " + ", ".join(need["Work item"].replace("", "(unnamed)")) + ". Select a mix or type an override.")
    calc_tot = add_total(calc, "Work item", ["Quantity (m3)", "Cement (kg)", "Cement (bags)"])
    st.caption("Calculated automatically")
    st.dataframe(calc_tot, hide_index=True, width="stretch",
                 column_config=num_cfg(calc_tot, {"Quantity (m3)": "%.2f", "Cement (kg/m3)": "%.0f", "Cement (kg)": "%.0f", "Cement (bags)": "%.1f"}))

    st.markdown("**2. Stock in bags**")
    s = st.columns(4)
    opening = s[0].number_input("Opening stock", 0.0, value=100.0, step=10.0)
    received = s[1].number_input("Received", 0.0, value=1080.0, step=10.0)
    returned = s[2].number_input("Returned / rejected", 0.0, value=0.0, step=10.0)
    closing = s[3].number_input("Closing stock", 0.0, value=150.0, step=10.0)
    consumed = opening + received - returned - closing
    st.caption(f"Actual consumed = opening + received − returned − closing = {consumed:,.1f} bags ({consumed * bag:,.0f} kg)")
    if consumed < 0:
        st.error("Closing stock is higher than opening + received − returned. Check the stock entries.")

    st.markdown("**3. Result**")
    cr = cement_recon(calc[["Work item", "Quantity (m3)", "Cement (kg/m3)"]], waste, bag, opening, received, returned, closing, under)
    k = st.columns(4)
    k[0].metric("Theoretical (kg)", f"{cr['theoretical']:,.0f}")
    k[0].caption(f"{cr['theoretical'] / bag:,.0f} bags")
    k[1].metric("Allowed with wastage (kg)", f"{cr['allowed']:,.0f}")
    k[1].caption(f"{cr['allowed'] / bag:,.0f} bags")
    k[2].metric("Actual consumed (kg)", f"{cr['actual']:,.0f}")
    k[2].caption(f"{cr['actual'] / bag:,.0f} bags")
    k[3].metric("Variance vs theoretical", f"{cr['variance_pct']:+.1f} %" if cr["theoretical"] else "n/a")
    (st.success if cr["status"] == "Within allowance" else st.error if cr["status"].startswith("Excess") else st.warning)(cr["status"])
    ctab = pd.DataFrame({
        "Particular": ["Opening stock (bags)", "Received (bags)", "Returned / rejected (bags)", "Closing stock (bags)", "Actual consumed (bags)",
                       "Theoretical requirement (kg)", "Allowed incl. wastage (kg)", "Actual consumed (kg)", "Variance vs allowed (kg)",
                       "Variance vs theoretical (%)", "Status"],
        "Value": [f"{opening:,.1f}", f"{received:,.1f}", f"{returned:,.1f}", f"{closing:,.1f}", f"{consumed:,.1f}",
                  f"{cr['theoretical']:,.1f}", f"{cr['allowed']:,.1f}", f"{cr['actual']:,.1f}", f"{cr['variance']:+,.1f}",
                  "n/a" if pd.isna(cr["variance_pct"]) else f"{cr['variance_pct']:+.2f}", cr["status"]],
    })
    body += ("<h2>Cement reconciliation</h2>"
             + table_html(fmt_table(calc_tot, {"Quantity (m3)": 2, "Cement (kg/m3)": 0, "Cement (kg)": 0, "Cement (bags)": 1}))
             + table_html(ctab))
    sheets["Cement"] = ctab
    sheets["Cement works"] = calc_tot

# ------------------------------------------------------------ steel
with t2:
    st.info("Unit weight is calculated as d²/162.2 kg/m. Enter the work done and the stock. Lengths, weights, theoretical steel, variance and status are calculated for you.")
    ss.setdefault("stl_stock_v", 0)
    mode = st.radio("How do you want to enter the work done?", ["Member-wise BBS (totals calculated)", "Total length per diameter"], horizontal=True, key="stl_mode")
    c = st.columns(3)
    sw = c[0].number_input("Allowed wastage (%)", 0.0, 20.0, 3.0, 0.5, key="stl_waste", help="Cutting waste and laps not already in the BBS.")
    bar_len = c[1].number_input("Standard bar length (m)", 1.0, 20.0, 12.0, 0.5, key="stl_len", help="Used to convert kg into number of bars.")

    st.markdown("**1. Work done: bar bending schedule**")
    detail_tot = None
    if mode.startswith("Member"):
        if "stl_bbs" not in ss:
            ss["stl_bbs"] = bbs_sample()
        st.caption("One row per bar mark. Total length = members × bars per member × cut length.")
        bbs_in = st.data_editor(
            ss["stl_bbs"], key="stl_bbs_ed", num_rows="dynamic", hide_index=True, width="stretch",
            column_config={
                "Member / Description": st.column_config.TextColumn("Member / Description", width="large"),
                "Dia (mm)": st.column_config.SelectboxColumn("Dia (mm)", options=DIA_OPTIONS),
                "Members (nos)": st.column_config.NumberColumn("Members (nos)", min_value=0.0, step=1.0, format="%d"),
                "Bars / member": st.column_config.NumberColumn("Bars / member", min_value=0.0, step=1.0, format="%d"),
                "Cut length (m)": st.column_config.NumberColumn("Cut length (m)", min_value=0.0, step=0.05, format="%.2f"),
            },
        )
        detail = bbs_member_calc(bbs_in)
        bbs = bbs_by_dia(detail)
        shown = detail.copy()
        shown["Dia (mm)"] = shown["Dia (mm)"].map(dia_txt)
        detail_tot = add_total(shown, "Member / Description", ["Weight (kg)"])
        st.caption("Calculated automatically")
        st.dataframe(detail_tot, hide_index=True, width="stretch",
                     column_config=num_cfg(detail_tot, {"Members (nos)": "%d", "Bars / member": "%d", "Cut length (m)": "%.2f", "Unit weight (kg/m)": "%.3f"}))
    else:
        if "stl_quick" not in ss:
            ss["stl_quick"] = quick_bbs_sample()
        st.caption("BBS length = total cut length from your bar bending schedule for the work done.")
        q = st.data_editor(
            ss["stl_quick"], key="stl_quick_ed", num_rows="dynamic", hide_index=True, width="stretch",
            column_config={
                "Dia (mm)": st.column_config.SelectboxColumn("Dia (mm)", options=DIA_OPTIONS),
                "BBS length (m)": st.column_config.NumberColumn("BBS length (m)", min_value=0.0, step=1.0, format="%.1f"),
            },
        )
        qq = q.copy()
        qq["Dia (mm)"] = to_num(qq["Dia (mm)"])
        qq["BBS length (m)"] = to_num(qq["BBS length (m)"]).fillna(0.0)
        bbs = bbs_by_dia(qq[qq["Dia (mm)"].notna()], "BBS length (m)")

    st.markdown("**2. Stock register (kg)**")
    if "stl_stock" not in ss or "Returned (kg)" not in ss["stl_stock"].columns:
        ss["stl_stock"] = stock_sample()
    st.caption("Actual used = opening + received − returned − closing.")
    st.button("Add diameters from the BBS", on_click=sync_stock, args=(sorted(bbs["Dia (mm)"].dropna().unique()),),
              help="Adds a stock row for every diameter in the BBS that is not in the register yet.")
    stock = st.data_editor(
        ss["stl_stock"], key=f"stl_stock_ed_{ss['stl_stock_v']}", num_rows="dynamic", hide_index=True, width="stretch",
        column_config={
            "Dia (mm)": st.column_config.SelectboxColumn("Dia (mm)", options=DIA_OPTIONS),
            **{c_: st.column_config.NumberColumn(c_, min_value=0.0, step=10.0, format="%.1f") for c_ in STOCK_COLS[1:]},
        },
    )
    ss["stl_stock_latest"] = stock

    st.markdown("**3. Result**")
    sr = steel_recon(steel_combine(bbs, stock), sw, under, bar_len)
    if sr.empty:
        st.info("Enter at least one diameter.")
    else:
        th, al, ac = sr["Theoretical (kg)"].sum(), sr["Allowed incl. wastage (kg)"].sum(), sr["Actual used (kg)"].sum()
        var_pct = (ac / th - 1) * 100 if th else NAN
        k = st.columns(4)
        k[0].metric("Theoretical (kg)", f"{th:,.0f}")
        k[0].caption(f"{th / 1000:,.3f} t")
        k[1].metric("Allowed with wastage (kg)", f"{al:,.0f}")
        k[1].caption(f"{al / 1000:,.3f} t")
        k[2].metric("Actual used (kg)", f"{ac:,.0f}")
        k[2].caption(f"{ac / 1000:,.3f} t")
        k[3].metric("Variance vs theoretical", f"{var_pct:+.1f} %" if th else "n/a")
        k[3].caption(f"{ac - al:+,.0f} kg vs allowed")

        excess = sr[sr["Status"].str.startswith("Excess")]
        if not excess.empty:
            st.error("Excess consumption in: " + ", ".join(f"{dia_txt(d)} mm" for d in excess["Dia (mm)"]))
            overall = "Excess consumption"
        elif (sr["Status"] != "Within allowance").any():
            st.warning("Some diameters need attention. See the Status column.")
            overall = "Review required"
        else:
            st.success("All diameters are within the allowance.")
            overall = "Within allowance"
        for msg in ["Check stock entries", "No stock entered", "No BBS length"]:
            bad = sr[sr["Status"] == msg]
            if not bad.empty:
                st.caption(f"{msg}: " + ", ".join(f"{dia_txt(d)} mm" for d in bad["Dia (mm)"]))

        disp = sr.copy()
        disp["Dia (mm)"] = disp["Dia (mm)"].map(dia_txt)
        sums = ["Theoretical (kg)", "Allowed incl. wastage (kg)", "Opening (kg)", "Received (kg)", "Returned (kg)", "Closing (kg)",
                "Actual used (kg)", "Variance vs allowed (kg)"]
        plain = add_total(disp, "Dia (mm)", sums, {"Variance vs theoretical (%)": var_pct, "Status": overall})
        screen = plain.copy()
        screen["Status"] = [f"{status_icon(s_)} {s_}" if s_ else "" for s_ in screen["Status"].fillna("")]
        st.dataframe(screen, hide_index=True, width="stretch",
                     column_config=num_cfg(screen, {"Unit weight (kg/m)": "%.3f", "Variance vs theoretical (%)": "%+.1f", "Variance vs allowed (kg)": "%+.1f",
                                                    "Bars used (nos)": "%.1f"}))
        body += "<h2>Steel reconciliation</h2>"
        if detail_tot is not None and len(detail_tot) > 1:
            body += "<h3>Bar bending schedule</h3>" + table_html(fmt_table(detail_tot, {"Members (nos)": 0, "Bars / member": 0, "Cut length (m)": 2, "Unit weight (kg/m)": 3}))
            sheets["BBS"] = detail_tot
        body += table_html(fmt_table(plain, {"Unit weight (kg/m)": 3, "Variance vs theoretical (%)": 2, "Variance vs allowed (kg)": 1}))
        sheets["Steel"] = plain

info = {"Project": project, "Period": period, "Report date": date.today().strftime("%d %b %Y")}
publish(top, "Cement and Steel Reconciliation Statement", info_html(info) + body + sign_html(signatories()), "cement_steel_recon",
        extra=("Download Excel", xlsx_bytes(sheets), "BuildMinAI_Cement_Steel.xlsx"))
footer()