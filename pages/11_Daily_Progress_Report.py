from core.auth import require_login
require_login()
from core.ui import shell
shell(__file__)
from datetime import date
import pandas as pd
import streamlit as st
from core.brand import APP_CSS, actions, info_html, sign_html, signatories, table_html

st.markdown(APP_CSS, unsafe_allow_html=True)
st.title("Daily progress report")
top = st.container()
with st.container(border=True):
    a, b, c = st.columns(3)
    project, contractor, day = a.text_input("Project", ""), b.text_input("Contractor", ""), c.date_input("Date", date.today())
    a, b, c = st.columns(3)
    weather = a.selectbox("Weather", ["Clear", "Cloudy", "Light rain", "Heavy rain", "Fog"])
    hours = b.text_input("Working hours", "08:00 - 17:00")
    section = c.text_input("Section / chainage", "CH 0+000 to 2+000")

st.subheader("Work done today")
work = st.data_editor(pd.DataFrame([
    {"Activity": "Embankment fill", "Location": "CH 0+200-0+400", "Unit": "m3", "Today": 320.0, "Cumulative": 4200.0},
    {"Activity": "Granular subbase", "Location": "CH 0+000-0+150", "Unit": "m3", "Today": 95.0, "Cumulative": 810.0}]),
    num_rows="dynamic", key="work")
st.subheader("Manpower")
men = st.data_editor(pd.DataFrame([{"Trade": "Skilled labour", "Nos": 12, "Hours": 8.0}, {"Trade": "Unskilled labour", "Nos": 30, "Hours": 8.0},
                                   {"Trade": "Operators", "Nos": 6, "Hours": 8.0}]), num_rows="dynamic", key="men").fillna(0)
men["Man-hours"] = men["Nos"] * men["Hours"]
st.subheader("Equipment")
eq = st.data_editor(pd.DataFrame([{"Equipment": "Excavator", "Nos": 2, "Hours worked": 8.0, "Hours idle": 1.0, "Remark": ""},
                                  {"Equipment": "Roller", "Nos": 1, "Hours worked": 6.0, "Hours idle": 2.0, "Remark": "Breakdown 1 hr"}]),
                    num_rows="dynamic", key="eq")
st.subheader("Materials received")
mat = st.data_editor(pd.DataFrame([{"Material": "Aggregate", "Unit": "m3", "Qty": 60.0, "Supplier": ""}]), num_rows="dynamic", key="mat")
issues = st.text_area("Issues, delays and instructions", "")
a, b = st.columns(2)
a.metric("Workforce today", int(men["Nos"].sum()))
b.metric("Man-hours today", f"{men['Man-hours'].sum():,.0f}")

names = signatories()
info = {"Project": project, "Contractor": contractor, "Date": day.strftime("%d %b %Y"), "Weather": weather, "Working hours": hours, "Section": section}
body = (info_html(info) + "<h2>Work done today</h2>" + table_html(work.fillna("")) + "<h2>Manpower</h2>" + table_html(men)
        + "<h2>Equipment</h2>" + table_html(eq.fillna("")) + "<h2>Materials received</h2>" + table_html(mat.fillna(""))
        + f"<h2>Issues, delays and instructions</h2><p>{issues or 'None reported.'}</p>" + sign_html(names))
actions(top, "Daily Progress Report", body, f"dpr_{day:%Y%m%d}")
