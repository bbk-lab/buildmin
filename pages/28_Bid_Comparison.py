import os
from datetime import date
import pandas as pd
import streamlit as st

st.set_page_config(page_title="BuildMinAI", page_icon="assets/logo.png" if os.path.exists("assets/logo.png") else "🏗️", layout="wide")
from core.auth import require_login
from core.brand import info_html, sign_html, signatories, table_html
from core.green_calc import bid_sample, compare_bids
from core.green_ui import footer, publish, xlsx_bytes

require_login()
from core.ui import shell
shell(__file__)
ss = st.session_state
st.title("Bid Comparison")
st.caption("Rate-wise comparison of bidders | Ranking | Missing rates | Distance from the engineer's estimate")
top = st.container()
st.divider()

st.header("1. Upload the bids")
c1, c2 = st.columns([3, 1])
up = c1.file_uploader("Excel or CSV: one row per BOQ item, one rate column per bidder", type=["xlsx", "csv"])
with c2:
    st.write("")
    st.download_button("Download template", xlsx_bytes({"Bids": bid_sample()}), "BuildMinAI_Bid_Template.xlsx", width="stretch")
    if st.button("Try a sample", width="stretch"):
        ss["bid_sample"] = True
if up is not None:
    ss["bid_sample"] = False
    try:
        df = pd.read_csv(up) if up.name.lower().endswith(".csv") else pd.read_excel(up)
    except Exception as err:
        st.error(f"Could not read the file: {err}")
        st.stop()
elif ss.get("bid_sample"):
    df = bid_sample()
    st.success("Using the sample bids. Upload your own file to replace it.")
else:
    st.info("Upload your bids, download the template to fill in, or try the sample.")
    st.stop()
df = df.dropna(how="all").reset_index(drop=True)
cols = list(df.columns)
if len(cols) < 4:
    st.error("The file needs at least: description, quantity and one bidder column.")
    st.stop()

st.header("2. Check the columns")
guess = lambda *keys: next((c for c in cols if any(k in str(c).lower() for k in keys)), None)
a, b, c = st.columns(3)
qty = a.selectbox("Quantity", cols, index=cols.index(guess("quantity", "qty")) if guess("quantity", "qty") else 0)
est_opts = ["(none)"] + cols
g_est = guess("estimate", "engineer")
est = b.selectbox("Engineer's estimate rate (optional)", est_opts, index=est_opts.index(g_est) if g_est else 0)
est = None if est == "(none)" else est
rest = [x for x in cols if x not in (qty, est) and pd.api.types.is_numeric_dtype(df[x]) and x not in ("Item No.",)]
default_b = [x for x in rest if "bid" in str(x).lower()] or rest
bidders = c.multiselect("Bidder rate columns", rest, default=default_b)
if len(bidders) < 2:
    st.info("Select at least two bidder columns.")
    st.stop()
d1, d2, d3 = st.columns(3)
vat = d1.number_input("VAT (%)", 0.0, 100.0, 13.0, 0.5)
low = d2.number_input("Flag totals below (% of estimate)", 10.0, 100.0, 85.0, 1.0, help="Your own screening level for abnormally low bids. Follow your procurement rules.") if est else 85.0
dev = d3.number_input("Item deviation limit (± %)", 1.0, 200.0, 20.0, 1.0, help="Counts items priced far above or below the estimate (unbalanced bidding).") if est else 20.0

tot, items, unb, est_total = compare_bids(df, bidders, qty, est, vat, low, dev)
st.header("3. Comparison")
ranked = tot[tot["Rank"] != "Incomplete"].sort_values("Total excl. VAT (NPR)")
if not ranked.empty:
    best = ranked.iloc[0]
    k = st.columns(3)
    k[0].metric("Lowest complete bid", best["Bidder"], f"NPR {best['Total excl. VAT (NPR)']:,.2f}", delta_color="off")
    k[1].metric("Bids received", len(bidders))
    k[2].metric("Engineer's estimate", f"NPR {est_total:,.2f}" if est_total else "n/a")
if (tot["Flags"] != "").any():
    st.warning("Some bids need attention. See the Flags column.")
st.dataframe(tot, hide_index=True, width="stretch")
st.bar_chart(tot.set_index("Bidder")[["Total excl. VAT (NPR)"]])
if unb is not None:
    st.subheader("Unbalanced pricing check")
    st.dataframe(unb, hide_index=True, width="stretch")
with st.expander("Item-wise lowest, highest and average rates"):
    st.dataframe(items, hide_index=True, width="stretch")
st.caption("Bidders with missing rates are listed as Incomplete and are not ranked. Ranking is a screening tool. The evaluation itself follows your procurement rules.")

a, b = st.columns(2)
project = a.text_input("Project / tender name (for the report)", "")
tender = b.text_input("Tender no.", "")
info = {"Project": project, "Tender no.": tender, "VAT": f"{vat:g} %", "Report date": date.today().strftime("%d %b %Y")}
body = info_html(info) + "<h2>Bid summary</h2>" + table_html(tot) + ("<h2>Unbalanced pricing check</h2>" + table_html(unb) if unb is not None else "") + \
    "<h2>Item-wise rates</h2>" + table_html(items.fillna("")) + sign_html(signatories())
sheets = {"Summary": tot, "Items": items}
if unb is not None:
    sheets["Unbalanced"] = unb
publish(top, "Bid Comparison Statement", body, "bid_comparison", extra=("Download Excel", xlsx_bytes(sheets), "BuildMinAI_Bid_Comparison.xlsx"))
footer()