from core.auth import require_login
require_login()
from core.ui import shell
shell(__file__)
from datetime import date, timedelta
import pandas as pd
import streamlit as st
from core.brand import APP_CSS, actions, info_html, sign_html, signatories, table_html

st.markdown(APP_CSS, unsafe_allow_html=True)
st.title("RFI, submittal, NCR and inspection register")
top = st.container()
a, b = st.columns(2)
project = a.text_input("Project", "")
asof = b.date_input("As of date", date.today())
t = date.today()
rows = [["RFI-001", "RFI", "Clarify culvert invert level", "CH 2+500", "Contractor", t - timedelta(15), t - timedelta(8), "Open", None, ""],
        ["SUB-001", "Submittal", "Concrete mix design M25", "Structures", "Contractor", t - timedelta(20), t - timedelta(6), "Approved", t - timedelta(9), ""],
        ["NCR-001", "NCR", "Low compaction at subgrade", "CH 1+200-1+350", "Engineer", t - timedelta(10), t + timedelta(4), "Open", None, "Re-roll and retest"],
        ["IR-001", "Inspection request", "Pre-pour check, slab L2", "Block A", "Contractor", t - timedelta(3), t - timedelta(2), "Approved with comments", t - timedelta(2), ""]]
cols = ["Ref", "Type", "Subject", "Location", "Raised by", "Raised", "Due", "Status", "Closed", "Remarks"]
dc = st.column_config.DateColumn
ed = st.data_editor(pd.DataFrame(rows, columns=cols), num_rows="dynamic", key="reg", column_config={
    "Type": st.column_config.SelectboxColumn(options=["RFI", "Submittal", "NCR", "Inspection request"]),
    "Status": st.column_config.SelectboxColumn(options=["Open", "Answered", "Approved", "Approved with comments", "Rejected", "Closed"]),
    "Raised": dc(), "Due": dc(), "Closed": dc()})
d = ed.dropna(subset=["Ref"]).copy()
raised, due, closed = (pd.to_datetime(d[c]) for c in ("Raised", "Due", "Closed"))
d["Days open"] = (closed.fillna(pd.Timestamp(asof)) - raised).dt.days
live = d["Status"].isin(["Open", "Answered"])
d["Flag"] = ["Overdue" if (lv and dd < pd.Timestamp(asof)) else "" for lv, dd in zip(live, due)]
a, b, c = st.columns(3)
a.metric("Total items", len(d)); b.metric("Still open", int(live.sum())); c.metric("Overdue", int((d["Flag"] == "Overdue").sum()))
st.dataframe(d, hide_index=True)
summary = pd.crosstab(d["Type"], d["Status"]).reset_index()
st.subheader("Summary"); st.dataframe(summary, hide_index=True)
names = signatories()
out = d.copy()
for col in ("Raised", "Due", "Closed"):
    out[col] = pd.to_datetime(out[col]).dt.strftime("%d-%b-%Y").fillna("")
body = (info_html({"Project": project, "As of": asof.strftime("%d %b %Y")}) + "<h2>Summary</h2>" + table_html(summary)
        + "<h2>Register</h2>" + table_html(out.fillna("")).replace(">Overdue<", '><b class="bad">Overdue</b><') + sign_html(names))
actions(top, "Site Register", body, "site_register")
