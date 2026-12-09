from core.auth import require_login
require_login()
from core.ui import shell
shell(__file__)
import pandas as pd
import streamlit as st
from core.brand import APP_CSS, actions, info_html, sign_html, signatories, table_html
from core.site import line_svg, NAVY, RED

st.markdown(APP_CSS, unsafe_allow_html=True)
st.title("S-curve and progress status")
top = st.container()
a, b = st.columns(2)
project = a.text_input("Project", "")
value = b.number_input("Contract value (NPR, optional)", 0.0, value=0.0, step=100000.0)
months = [f"M{i}" for i in range(1, 13)]
plan = [2, 4, 7, 10, 12, 13, 13, 12, 10, 8, 5, 4]
act = [1.5, 3.5, 6, 8, 10] + [None] * 7
st.caption("Enter progress as % of the whole contract achieved in each month. Leave future actual months empty.")
ed = st.data_editor(pd.DataFrame({"Month": months, "Planned %": plan, "Actual %": act}), num_rows="dynamic", key="sc")
ed = ed.dropna(subset=["Month"]).reset_index(drop=True)
ed["Planned cumulative %"] = ed["Planned %"].fillna(0).cumsum()
ed["Actual cumulative %"] = ed["Actual %"].cumsum().where(ed["Actual %"].notna())
if abs(ed["Planned %"].sum() - 100) > 0.5:
    st.warning(f"Planned progress adds up to {ed['Planned %'].sum():.1f}%, not 100%.")
done = ed["Actual cumulative %"].last_valid_index()
if done is None:
    st.info("Enter at least one month of actual progress."); st.stop()
p, q = ed.loc[done, "Planned cumulative %"], ed.loc[done, "Actual cumulative %"]
spi = q / p if p else 0
c1, c2, c3, c4 = st.columns(4)
c1.metric("Planned to date", f"{p:.1f}%"); c2.metric("Actual to date", f"{q:.1f}%")
c3.metric("Variance", f"{q - p:+.1f}%"); c4.metric("Progress ratio (actual / planned)", f"{spi:.2f}")
msg = (f"At {ed.loc[done, 'Month']} the project is {abs(q - p):.1f}% " + ("behind" if q < p else "ahead of") + " the plan." if q != p else "On plan.")
(st.error if q < p else st.success)(msg)
st.line_chart(ed.set_index("Month")[["Planned cumulative %", "Actual cumulative %"]])
extra = ""
if value:
    extra = table_html(pd.DataFrame({"Particular": ["Planned value to date (NPR)", "Earned value to date (NPR)", "Shortfall (NPR)"],
                                     "Amount": [value * p / 100, value * q / 100, value * (p - q) / 100]}))
names = signatories()
svg = line_svg(list(ed["Month"]), {"Planned": (list(ed["Planned cumulative %"]), NAVY), "Actual": (list(ed["Actual cumulative %"]), RED)})
body = (info_html({"Project": project, "Status month": ed.loc[done, "Month"], "Contract value (NPR)": f"{value:,.0f}"}) + "<h2>S-curve</h2>" + svg
        + f"<h2>Status</h2><p>{msg} Progress ratio {spi:.2f}.</p>" + extra + "<h2>Monthly progress</h2>" + table_html(ed.fillna("")) + sign_html(names))
actions(top, "Progress Status and S-curve", body, "s_curve")
