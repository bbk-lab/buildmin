from core.auth import require_login
require_login()
from core.ui import shell
shell(__file__)
import pandas as pd
import streamlit as st
from core.boq import load_boq

st.title("BOQ version comparison")
a, b = st.columns(2)
fa = a.file_uploader("Old version", type=["xlsx", "csv"], key="old")
fb = b.file_uploader("New version", type=["xlsx", "csv"], key="new")
if not (fa and fb):
    st.info("Upload both versions to compare."); st.stop()
try:
    old, new = load_boq(fa), load_boq(fb)
except Exception as e:
    st.error(str(e)); st.stop()
for d in (old, new):
    d["key"] = d["Item"].str.lower().str.replace(r"\s+", " ", regex=True)
m = old.merge(new, on="key", how="outer", suffixes=(" old", " new"), indicator=True)
def status(r):
    if r["_merge"] == "left_only": return "Removed"
    if r["_merge"] == "right_only": return "Added"
    if r["Qty old"] != r["Qty new"] or r["Rate old"] != r["Rate new"]: return "Changed"
    return "Same"
m["Status"] = m.apply(status, axis=1)
m["Item"] = m["Item new"].fillna(m["Item old"])
m["Old amount"] = (m["Qty old"] * m["Rate old"]).fillna(0)
m["New amount"] = (m["Qty new"] * m["Rate new"]).fillna(0)
m["Difference"] = m["New amount"] - m["Old amount"]
out = m[["Item", "Status", "Qty old", "Qty new", "Rate old", "Rate new", "Old amount", "New amount", "Difference"]]
c1, c2 = st.columns(2)
c1.metric("Net change (NPR)", f"{out['Difference'].sum():,.0f}")
c2.metric("Items changed, added or removed", int((out.Status != "Same").sum()))
show = st.multiselect("Show", ["Changed", "Added", "Removed", "Same"], ["Changed", "Added", "Removed"])
st.dataframe(out[out.Status.isin(show)], hide_index=True)
st.caption("Items are matched by description text. Rename items consistently between versions for best results.")
st.download_button("Download comparison (CSV)", out.to_csv(index=False), "boq_comparison.csv")
