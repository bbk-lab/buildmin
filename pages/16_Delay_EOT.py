from core.auth import require_login
require_login()
from core.ui import shell
shell(__file__)
from datetime import date
import pandas as pd
import streamlit as st
from core.brand import APP_CSS, actions, info_html, sign_html, signatories, table_html
from core.site import eot

st.markdown(APP_CSS, unsafe_allow_html=True)
st.title("Delay and extension of time (EOT) calculator")
top = st.container()
a, b = st.columns(2)
project = a.text_input("Project", "")
completion = b.date_input("Contract completion date", date(2027, 12, 31))
rows = [["Late handover of site section", date(2027, 2, 1), date(2027, 2, 20), "Employer", "Yes", "No"],
        ["Exceptionally heavy rain", date(2027, 7, 10), date(2027, 7, 18), "Neutral", "Yes", "No"],
        ["Equipment breakdown", date(2027, 3, 5), date(2027, 3, 12), "Contractor", "Yes", "No"],
        ["Design change, culvert type", date(2027, 2, 15), date(2027, 3, 2), "Employer", "Yes", "Yes"]]
dc = st.column_config.DateColumn
ed = st.data_editor(pd.DataFrame(rows, columns=["Event", "Start", "End", "Cause", "Critical", "Concurrent"]), num_rows="dynamic", key="eot",
                    column_config={"Start": dc(), "End": dc(), "Cause": st.column_config.SelectboxColumn(options=["Employer", "Contractor", "Neutral"]),
                                   "Critical": st.column_config.SelectboxColumn(options=["Yes", "No"]),
                                   "Concurrent": st.column_config.SelectboxColumn(options=["Yes", "No"])})
st.caption("Critical = the event delayed the critical path. Concurrent = it overlapped a contractor-caused delay.")
d, total, time_days, cost_days = eot(ed)
if (d["Days"] < 1).any():
    st.warning("An event ends before it starts. Check the dates.")
revised = completion + pd.Timedelta(days=time_days)
c1, c2, c3, c4 = st.columns(4)
c1.metric("All delay days (no double counting)", total); c2.metric("Time extension days", time_days)
c3.metric("Days eligible for cost", cost_days); c4.metric("Revised completion", revised.strftime("%d %b %Y"))
st.dataframe(d, hide_index=True)
st.info("Time extension counts employer-caused and neutral critical delays. Cost counts employer-caused critical delays that are not concurrent. "
        "Overlapping days are counted once. Check the rules, notice periods and evidence required by your contract before claiming.")
names = signatories()
out = d.copy()
for col in ("Start", "End"):
    out[col] = pd.to_datetime(out[col]).dt.strftime("%d-%b-%Y")
summ = pd.DataFrame({"Particular": ["Contract completion date", "Total delay days (no double counting)", "Time extension days", "Days eligible for cost", "Revised completion date"],
                     "Value": [completion.strftime("%d-%b-%Y"), total, time_days, cost_days, revised.strftime("%d-%b-%Y")]})
body = info_html({"Project": project}) + "<h2>Delay events</h2>" + table_html(out) + "<h2>Assessment</h2>" + table_html(summ) + \
       "<p style='font-size:12px'>Assessment follows the stated cause, critical-path and concurrency flags. Entitlement depends on the contract terms, notices and records.</p>" + sign_html(names)
actions(top, "Delay and EOT Assessment", body, "eot")
