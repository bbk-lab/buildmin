from core.auth import require_login
require_login()
from core.ui import shell
shell(__file__)
from datetime import date, timedelta
import pandas as pd
import streamlit as st
from core.brand import APP_CSS, actions, info_html, sign_html, signatories, table_html, show_html
from core.site import cpm, gantt_svg

st.markdown(APP_CSS, unsafe_allow_html=True)
st.title("CPM scheduler and look-ahead")
top = st.container()
a, b, c = st.columns(3)
project = a.text_input("Project", "")
start = b.date_input("Project start date", date.today())
data_date = c.date_input("Data date (for the look-ahead)", date.today())
acts = pd.DataFrame([["A", "Site clearing", 10, ""], ["B", "Earthwork cutting", 25, "A"], ["C", "Culvert construction", 20, "A"],
                     ["D", "Embankment", 30, "B"], ["E", "Subbase", 15, "C,D"], ["F", "Base course", 12, "E"],
                     ["G", "Drainage works", 18, "C"], ["H", "Asphalt surfacing", 10, "F,G"], ["I", "Road furniture", 8, "H"]],
                    columns=["ID", "Activity", "Duration", "Predecessors"])
st.caption("Duration in days. Predecessors are activity IDs separated by commas. Links are finish-to-start.")
ed = st.data_editor(acts, num_rows="dynamic", key="cpm")
try:
    r, end = cpm(ed)
except ValueError as e:
    st.error(str(e)); st.stop()
r["Start date"] = [(start + timedelta(days=int(x))).strftime("%d-%b-%Y") for x in r["ES"]]
r["Finish date"] = [(start + timedelta(days=max(int(x) - 1, 0))).strftime("%d-%b-%Y") for x in r["EF"]]
crit = " > ".join(r[r["Critical"]].sort_values("ES")["ID"])
finish = (start + timedelta(days=max(int(end) - 1, 0))).strftime("%d %b %Y")
m1, m2 = st.columns(2)
m1.metric("Project duration (days)", f"{end:g}"); m2.metric("Finish date", finish)
st.success(f"Critical path: {crit}")
st.dataframe(r, hide_index=True)
show_html(f"<div style='background:#fff;padding:8px'>{gantt_svg(r)}</div>", 40 + 24 * len(r))
n = st.number_input("Look-ahead window (days)", 7, 90, 21)
la = r[(pd.to_datetime(r["Start date"]) >= pd.Timestamp(data_date)) & (pd.to_datetime(r["Start date"]) <= pd.Timestamp(data_date + timedelta(days=int(n))))]
st.subheader(f"Look-ahead: activities starting in the next {n} days")
st.dataframe(la[["ID", "Activity", "Start date", "Finish date", "Float"]], hide_index=True)
names = signatories()
body = (info_html({"Project": project, "Start date": start.strftime("%d %b %Y"), "Finish date": finish, "Duration (days)": f"{end:g}",
                   "Critical path": crit, "Data date": data_date.strftime("%d %b %Y")}) + "<h2>Bar chart</h2>" + gantt_svg(r)
        + "<h2>Schedule</h2>" + table_html(r) + f"<h2>Look-ahead, next {n} days</h2>" + table_html(la[["ID", "Activity", "Start date", "Finish date", "Float"]]) + sign_html(names))
actions(top, "Project Schedule", body, "schedule")
