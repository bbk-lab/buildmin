from core.auth import require_login
from core.store import save_load
require_login()
from core.ui import shell
shell(__file__)
from core.brand import actions, info_html, sign_html, signatories, table_html
import pandas as pd
import streamlit as st

st.title("Measurement book")
top = st.container()
start = pd.DataFrame([
    {"Item": "Excavation", "Unit": "m3", "Location": "CH 0+000-0+050", "Nos": 1.0, "L": 50.0, "B": 6.0, "D": 0.5, "Deduct": False},
    {"Item": "Excavation", "Unit": "m3", "Location": "Culvert at 0+025", "Nos": 1.0, "L": 6.0, "B": 1.5, "D": 0.5, "Deduct": True},
    {"Item": "Masonry", "Unit": "m3", "Location": "CH 0+100-0+130", "Nos": 2.0, "L": 30.0, "B": 0.6, "D": 1.8, "Deduct": False},
])
ed = st.data_editor(st.session_state.get("meas_df", start), num_rows="dynamic", key=f"meas_ed_{st.session_state.get('meas_df_ver', 0)}")
save_load("measurement", "meas_df", ed)
dims = ed[["Nos", "L", "B", "D"]].fillna(1.0)  # blank dimension counts as 1
ed["Quantity"] = (dims.prod(axis=1) * ed["Deduct"].map({True: -1, False: 1})).round(3)
st.dataframe(ed, hide_index=True)
st.subheader("Abstract of quantities")
abs_df = ed.groupby(["Item", "Unit"], as_index=False)["Quantity"].sum()
st.dataframe(abs_df, hide_index=True)
st.caption("Leave a dimension blank if it does not apply. Tick Deduct for openings and voids.")
st.download_button("Download abstract (CSV)", abs_df.to_csv(index=False), "abstract.csv")

with st.expander("Details for the report"):
    q1, q2, q3 = st.columns(3)
    info = {"Project": q1.text_input("Project", ""), "Contract no.": q2.text_input("Contract no.", ""), "Book / page": q3.text_input("Book / page", "")}
names = signatories()
body = info_html(info) + "<h2>Measurements</h2>" + table_html(ed) + "<h2>Abstract of quantities</h2>" + table_html(abs_df) + sign_html(names)
actions(top, "Measurement Book", body, "measurement_book")
