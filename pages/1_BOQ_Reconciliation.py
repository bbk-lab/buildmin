import os
from datetime import date
from io import BytesIO
import pandas as pd
import streamlit as st
st.set_page_config(page_title="BuildMinAI", page_icon="assets/favicon.png" if os.path.exists("assets/favicon.png") else None, layout="wide", initial_sidebar_state="collapsed")
from core.auth import require_login
from core.boq_recon import (XLSX_MIME, auto_map, best_sheet, build_df, build_excel, find_header_row, make_template,
                            prepare_boq, read_rows, reconcile, run_checks, summarise)
from core.boq_extras import (DEFAULT_VAT, DOCX_MIME, build_docx, control_table, control_total, detailed_sample_xlsx,
                             manual_xlsx, print_table, sample_totals)
from core.brand import actions, info_html, sign_html, signatories, table_html

require_login()
from core.ui import shell
shell(__file__)
ss = st.session_state
st.title("BOQ Reconciliation")
st.caption("BOQ upload | PDF extraction | Total check | Quantity reconciliation | Progress monitoring")
top = st.container()
st.divider()


def sample_file(kind):
    if kind == "detailed":
        data, nm = detailed_sample_xlsx(), "sample_detailed_boq.xlsx"
    else:
        data, nm = make_template(sample=True), "sample_boq.xlsx"
    buf = BytesIO(data)
    buf.name, buf.size = nm, len(data)
    return buf


def manual_source():
    """Lets the user type their own BOQ items instead of uploading a file."""
    if ss.get("manual_bytes") is None:
        st.subheader("Type your own BOQ")
        st.caption("Enter your first items here. You can add, change or delete items again in step 4, so this does not need to be complete.")
        ver = ss.get("manual_ver", 0)
        if ss.get("manual_seed_ver") != ver:
            txt = lambda: pd.Series([""] * 6, dtype="object")
            num = lambda: pd.Series([None] * 6, dtype="float64")
            ss["manual_seed"], ss["manual_seed_ver"] = pd.DataFrame({"Item No.": txt(), "Description": txt(), "Unit": txt(), "BOQ Quantity": num(), "Rate (NPR)": num()}), ver
        num_cfg = st.column_config.NumberColumn(min_value=0.0, format="%.2f")
        typed = st.data_editor(ss["manual_seed"], key=f"manual_editor_{ver}", num_rows="dynamic", hide_index=True, width="stretch",
                               column_config={"BOQ Quantity": num_cfg, "Rate (NPR)": num_cfg})
        ok = typed[typed["Description"].fillna("").astype(str).str.strip().ne("") & (pd.to_numeric(typed["BOQ Quantity"], errors="coerce") > 0)]
        if ok.empty:
            st.info("Add at least one item with a description and a quantity to continue.")
        if st.button("Start with these items", type="primary", disabled=ok.empty, width="stretch"):
            ss["manual_bytes"] = manual_xlsx(ok)
            st.rerun()
        st.stop()
    buf = BytesIO(ss["manual_bytes"])
    buf.name, buf.size = "my_own_boq.xlsx", len(ss["manual_bytes"])
    left_c, right_c = st.columns([4, 1])
    left_c.success("Working on your own BOQ. Add your total in step 3 and edit everything in step 4.")
    if right_c.button("Start over", width="stretch"):
        ss["manual_bytes"], ss["manual_ver"], ss["boq_sig"] = None, ss.get("manual_ver", 0) + 1, None
        st.rerun()
    return buf


def same(a, b):
    try:
        return a.reset_index(drop=True).astype(str).equals(b.reset_index(drop=True).astype(str))
    except Exception:
        return False


# =====================================================
# 1. UPLOAD
# =====================================================
st.header("1. Upload your BOQ")
c1, c2 = st.columns([3, 1])
uploaded = c1.file_uploader("Excel, CSV or PDF", type=["xlsx", "xls", "csv", "pdf"])
with c2:
    st.write("")
    st.download_button("Download BOQ template", make_template(), "BuildMindAI_BOQ_Template.xlsx", mime=XLSX_MIME, width="stretch")
    if st.button("Start my own BOQ", width="stretch", type="primary", help="Type your own items and rates. No file needed."):
        ss["use_sample"] = "manual"
    if st.button("Try a quick sample", width="stretch"):
        ss["use_sample"] = "quick"
    if st.button("Try a detailed sample", width="stretch", help="Six bills with headings, sub-totals, VAT and grand total."):
        ss["use_sample"] = "detailed"
if uploaded is not None:
    ss["use_sample"] = None
sample_kind = ss.get("use_sample")
if sample_kind is True:  # older session value
    sample_kind = "quick"
manual = uploaded is None and sample_kind == "manual"
if manual:
    src = manual_source()
else:
    src = uploaded if uploaded is not None else (sample_file(sample_kind) if sample_kind else None)
if src is None:
    st.info("Upload your BOQ, start your own, download the template to fill in, or try a sample to see how it works.")
    st.stop()
is_detailed = uploaded is None and sample_kind == "detailed"
if uploaded is None and not manual:
    st.success(f"Using the built-in {'detailed' if is_detailed else 'quick'} sample BOQ. Upload your own file above to replace it. "
               "Every value can be edited in step 4.")

name = src.name.lower()
kind = "pdf" if name.endswith(".pdf") else "csv" if name.endswith(".csv") else "excel"
sheet = None
try:
    if kind == "excel":
        xl = pd.ExcelFile(src)
        sheet = st.selectbox("Worksheet", xl.sheet_names, index=best_sheet(xl), key=f"sheet_{name}_{src.size}")
        src.seek(0)
    with st.spinner("Reading the file..."):
        rows, pages = read_rows(src, kind, sheet)
except Exception as err:
    hint = " Save .xls files as .xlsx and try again." if name.endswith(".xls") else ""
    st.error(f"Could not read the file: {err}.{hint}")
    st.stop()
if len(rows) < 2:
    st.error("No table was found. A scanned PDF needs OCR first, which is not available yet. Try the Excel template instead.")
    st.stop()

fsig = f"{name}_{src.size}_{sheet}"
detected = find_header_row(rows)
hdr = st.number_input("Header row (detected automatically, change it if the columns look wrong)", 1, len(rows), detected + 1, key=f"hdr_{fsig}")
df = build_df(rows, int(hdr) - 1, pages)
if df.empty:
    st.error("The table has no data rows under that header row.")
    st.stop()
with st.expander(f"Preview of the data read ({len(df)} rows)"):
    st.dataframe(df.head(25), hide_index=True, width="stretch")

# =====================================================
# 2. COLUMN MAPPING AND CHECKS
# =====================================================
st.divider()
st.header("2. Check the columns")
cols = list(df.columns)
guess = auto_map(cols)
opt = ["(none)"] + cols
a, b, c = st.columns(3)
m = {"desc": a.selectbox("Item description", cols, index=cols.index(guess["desc"]) if guess["desc"] in cols else 0, key=f"m_desc_{fsig}_{hdr}"),
     "unit": a.selectbox("Unit", cols, index=cols.index(guess["unit"]) if guess["unit"] in cols else 0, key=f"m_unit_{fsig}_{hdr}"),
     "qty": b.selectbox("BOQ quantity", cols, index=cols.index(guess["qty"]) if guess["qty"] in cols else 0, key=f"m_qty_{fsig}_{hdr}"),
     "rate": b.selectbox("Rate (NPR)", cols, index=cols.index(guess["rate"]) if guess["rate"] in cols else 0, key=f"m_rate_{fsig}_{hdr}")}
for key, label, col in (("amount", "Amount (optional, used to cross-check)", c), ("executed", "Executed quantity (optional)", c), ("itemno", "Item no. (optional)", c)):
    v = col.selectbox(label, opt, index=opt.index(guess[key]) if guess[key] in opt else 0, key=f"m_{key}_{fsig}_{hdr}")
    m[key] = None if v == "(none)" else v
include_all = st.checkbox("Also include rows without a quantity (headings, subtotals)", False, key=f"inc_{fsig}")
items, excluded, stated = prepare_boq(df, m, include_all)
if items.empty:
    st.error("No BOQ items were found. Check the quantity and description columns above, or the header row.")
    st.stop()
st.success(f"{len(items)} BOQ items read. {len(excluded)} heading or subtotal rows were left out.")
if len(excluded):
    with st.expander("Rows left out"):
        st.dataframe(excluded, hide_index=True, width="stretch")
with st.expander("BOQ data checks", expanded=any(level == "warning" for level, _ in run_checks(items, stated))):
    for level, msg in run_checks(items, stated):
        getattr(st, level)(msg)

# =====================================================
# 3. YOUR BOQ TOTAL (VAT, CONTINGENCY)
# =====================================================
st.divider()
st.header("3. Enter your BOQ total")
st.caption("Optional but recommended. Type the total printed in your BOQ. It is compared with your items here, and again live while you edit in step 4.")
items_value = float(pd.to_numeric(items["BOQ Amount (NPR)"], errors="coerce").sum())
sample_t = sample_totals() if is_detailed else None
k1, k2, k3, k4 = st.columns(4)
basis = k1.radio("The total you will enter is", ["Including VAT", "Excluding VAT"], key=f"ct_basis_{fsig}")
vat_pct = k2.number_input("VAT (%)", 0.0, 100.0, DEFAULT_VAT, 0.5, key=f"ct_vat_{fsig}", help="Nepal standard VAT is 13%. Use 0 if your BOQ has no VAT.")
cont_pct = k3.number_input("Contingency (%)", 0.0, 100.0, 0.0, 0.5, key=f"ct_cont_{fsig}", help="Added on the items total before VAT.")
other_add = k4.number_input("Other additions (NPR)", 0.0, value=0.0, step=1000.0, format="%.2f", key=f"ct_other_{fsig}",
                            help="Provisional sums, price adjustment or any amount added before VAT.")
entered = st.number_input("Total amount in your BOQ (NPR)", 0.0, value=sample_t["grand"] if sample_t else 0.0, step=1000.0,
                          format="%.2f", key=f"ct_total_{fsig}")
inc_vat = basis == "Including VAT"


def show_check(amount):
    chk = control_total(amount, entered, inc_vat, vat_pct, cont_pct, other_add)
    v1, v2, v3 = st.columns(3)
    v1.metric("Calculated from your items", f"NPR {chk['expected']:,.2f}")
    v2.metric("Total you entered", f"NPR {chk['entered']:,.2f}")
    v3.metric("Difference", f"NPR {chk['diff']:+,.2f}", f"{chk['diff_pct']:+.2f}%", delta_color="off")
    if chk["status"] == "matched":
        st.success("Your items add up to your BOQ total.")
    else:
        if chk["status"] == "higher":
            st.warning(f"Your BOQ total is NPR {abs(chk['diff']):,.2f} higher than your items. Some items may be missing, or a quantity or rate is too low.")
        else:
            st.warning(f"Your BOQ total is NPR {abs(chk['diff']):,.2f} lower than your items. A quantity or rate may be too high, or VAT and contingency differ.")
        if chk["hint"]:
            st.info(chk["hint"])
    return chk


if entered > 0:
    chk = show_check(items_value)
    with st.expander("How the total was built", expanded=chk["status"] != "matched"):
        st.dataframe(control_table(chk), hide_index=True, width="stretch")
else:
    st.info(f"Items total read so far: NPR {items_value:,.2f} (before VAT). Enter your BOQ total above to compare.")

# =====================================================
# 4. EDIT YOUR BOQ AND ENTER EXECUTED QUANTITIES
# =====================================================
st.divider()
st.header("4. Edit your BOQ and enter executed quantities")
a, b = st.columns(2)
project = a.text_input("Project name (for the report)", "")
contract = b.text_input("Contract no.", "")
st.caption("Everything in the table can be edited: item no., description, unit, quantity, rate and executed quantity. "
           "Add items in the empty row at the bottom, or select a row and press Delete. The BOQ amount is editable too: change the quantity or rate and the amount follows, or type the amount directly and the rate is worked out from it.")
AMT, QTY = "BOQ Amount (NPR)", "BOQ Quantity"
RATE = next((c for c in items.columns if "rate" in str(c).lower()), None)


def recalc(d):
    """Keeps amount, quantity and rate consistent after edits.
    - quantity or rate edited, amount untouched -> amount = quantity x rate
    - amount edited (typed directly)            -> amount is kept and rate = amount / quantity
    """
    d = d.copy()
    if QTY not in d.columns or AMT not in d.columns:
        return d
    base = ss["boq_base"].reindex(d.index)
    nan = pd.Series(float("nan"), index=d.index)
    num = lambda df, c: pd.to_numeric(df[c], errors="coerce") if c in df.columns else nan
    eq = lambda x, y: x.fillna(-1).eq(y.fillna(-1))
    q, r, am = num(d, QTY), num(d, RATE) if RATE else nan, num(d, AMT)
    amt_changed = ~eq(am, num(base, AMT))
    qr_changed = ~(eq(q, num(base, QTY)) & eq(r, num(base, RATE) if RATE else nan))
    if RATE is not None:
        m1 = qr_changed & ~amt_changed
        d.loc[m1, AMT] = (q.fillna(0) * r.fillna(0)).round(2)[m1]
        m2 = amt_changed & q.gt(0)
        d.loc[m2, RATE] = (am[m2] / q[m2]).round(6)
    return d


sig = (fsig, hdr, tuple(map(str, m.values())), include_all)
if ss.get("boq_sig") != sig:
    ss["boq_sig"], ss["boq_base"], ss["boq_saved"] = sig, items.copy(), None
    ss["boq_ver"] = ss.get("boq_ver", 0) + 1
edited = st.data_editor(ss["boq_base"], key=f"boq_ed_{ss['boq_ver']}", num_rows="dynamic", hide_index=True, width="stretch",
                        column_config={AMT: st.column_config.NumberColumn(AMT, min_value=0.0, step=0.01, format="%.2f"),
                                       "Executed Quantity": st.column_config.NumberColumn("Executed Quantity", min_value=0, step=0.01, format="%.2f")})
live = recalc(edited)
live_value = float(pd.to_numeric(live[AMT], errors="coerce").sum())
st.markdown(f"**Items total now: NPR {live_value:,.2f}** (before VAT, {len(live)} items)")
if entered > 0:
    show_check(live_value)
if st.button("Done: save and calculate", type="primary", width="stretch"):
    ss["boq_saved"] = live.reset_index(drop=True).copy()
    ss["boq_base"] = ss["boq_saved"].copy()
    ss["boq_ver"] += 1
    st.rerun()
if ss.get("boq_saved") is None:
    st.info("Enter the work done so far, then press Done to see your dashboard.")
    st.stop()
if not same(live, ss["boq_saved"]):
    st.warning("You have changes that are not saved yet. Press Done to update the results below.")

# =====================================================
# 5. RESULTS
# =====================================================
analysis = reconcile(ss["boq_saved"])
kpis, units, status = summarise(analysis)
st.divider()
st.header("5. Dashboard")
c1, c2, c3 = st.columns(3)
c1.metric("Original BOQ value", f"NPR {kpis['Original BOQ value (NPR)']:,.2f}")
c2.metric("Executed value", f"NPR {kpis['Executed value (NPR)']:,.2f}")
c3.metric("Remaining BOQ value", f"NPR {kpis['Remaining BOQ value (NPR)']:,.2f}")
c4, c5, c6 = st.columns(3)
c4.metric("Total BOQ items", kpis["Total BOQ items"])
c5.metric("Completed items", kpis["Completed items"])
c6.metric("Over-executed items", kpis["Over-executed items"])
fp = kpis["Overall financial progress (%)"]
st.metric("Overall financial progress", f"{fp:.2f}%")
st.progress(min(max(fp, 0.0), 100.0) / 100)
if fp > 100:
    st.warning("Executed value is more than the original BOQ value.")
if analysis["Work Status"].isin(["Review BOQ Quantity", "Review Rate"]).any():
    st.warning("Some items have a missing quantity or rate. Look for 'Review' in the status column.")

# The total check is repeated on the value the dashboard really uses, so the report is consistent.
final_chk = control_total(kpis["Original BOQ value (NPR)"], entered, inc_vat, vat_pct, cont_pct, other_add) if entered > 0 else None
if final_chk is not None and final_chk["status"] != "matched":
    st.warning(f"BOQ total check: your entered total differs from the dashboard BOQ value by NPR {abs(final_chk['diff']):,.2f}. "
               "This can happen if you edited quantities or rates in step 4.")

left, right = st.columns(2)
with left:
    st.subheader("Where the remaining value is")
    top10 = analysis.nlargest(10, "Remaining Amount (NPR)")[["Description", "Remaining Amount (NPR)"]].copy()
    top10["Description"] = top10["Description"].str.slice(0, 32)
    st.bar_chart(top10.set_index("Description"), horizontal=True)
with right:
    st.subheader("Work status")
    st.bar_chart(status.set_index("Work Status"))

st.subheader("Item-wise progress")
wanted = st.multiselect("Show items with status", sorted(analysis["Work Status"].unique()), default=sorted(analysis["Work Status"].unique()))
view = analysis[analysis["Work Status"].isin(wanted)][["Item No.", "Description", "Unit", "BOQ Quantity", "Executed Quantity", "Remaining Quantity", "Progress (%)", "Work Status"]]
st.dataframe(view, hide_index=True, width="stretch", column_config={
    "Progress (%)": st.column_config.ProgressColumn("Progress", min_value=0, max_value=100, format="%.1f%%")})
st.subheader("Unit-wise progress")
st.caption("Adds up quantities of different items that share a unit, so treat it as an indication only.")
st.dataframe(units, hide_index=True, width="stretch")
with st.expander("Complete BOQ reconciliation"):
    st.dataframe(analysis, hide_index=True, width="stretch")
st.subheader("Work status summary")
st.dataframe(status, hide_index=True, width="stretch")

# =====================================================
# 6. EXPORT
# =====================================================
st.divider()
st.header("6. Export and print")
st.caption("The Word report is landscape A4, the table headers repeat on every page and each item shows its progress bar and status.")
names = signatories()
info = {"Project": project, "Contract no.": contract, "Report date": date.today().strftime("%d %b %Y")}
nice = {k: (f"{v:,.2f}" if isinstance(v, float) else v) for k, v in kpis.items()}
body = (info_html(info)
        + "<h2>Financial summary</h2>" + table_html(pd.DataFrame({"Particular": list(nice), "Value": [str(x) for x in nice.values()]}))
        + ("<h2>BOQ total verification</h2>" + table_html(control_table(final_chk)) if final_chk is not None else "")
        + "<h2>Item-wise work progress</h2>" + table_html(print_table(analysis))
        + "<h2>Unit-wise progress</h2>" + table_html(units) + "<h2>Work status</h2>" + table_html(status) + sign_html(names))
xlsx = build_excel(analysis, units, status, kpis, excluded)
actions(top, "BOQ Reconciliation Report", body, "boq_reconciliation", extra=("Download Excel report", xlsx, "BuildMindAI_BOQ_Reconciliation.xlsx"))
x1, x2 = st.columns(2)
x1.download_button("Download Excel report", xlsx, "BuildMindAI_BOQ_Reconciliation.xlsx", mime=XLSX_MIME, key="xl_bottom", width="stretch")
try:
    docx_bytes = build_docx("BOQ Reconciliation Report", info, nice, final_chk, analysis, units, status)
    x2.download_button("Download Word report (print-ready)", docx_bytes, "BuildMindAI_BOQ_Reconciliation.docx", mime=DOCX_MIME, key="docx_bottom", width="stretch")
except Exception as err:
    x2.warning(f"Word report could not be created: {err}")
st.caption("BuildMinAI | Construction Intelligence Platform. All quantities and calculations need engineering review and verification.")