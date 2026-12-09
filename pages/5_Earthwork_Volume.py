from core.auth import require_login
require_login()
from core.ui import shell
shell(__file__)
import pandas as pd
import streamlit as st
from core.calcs import avg_end_area

st.title("Cross-section earthwork volumes")
start = pd.DataFrame({"Chainage (m)": [0.0, 20.0, 40.0, 60.0, 80.0],
                      "Cut area (m2)": [4.2, 6.8, 9.1, 3.0, 0.0],
                      "Fill area (m2)": [0.0, 0.0, 1.5, 5.4, 8.2]})
ed = st.data_editor(start, num_rows="dynamic").dropna()
if len(ed) < 2:
    st.warning("Enter at least two stations.")
    st.stop()
rows = avg_end_area(list(map(tuple, ed.values)))
df = pd.DataFrame(rows)
st.dataframe(df, hide_index=True)
a, b, c = st.columns(3)
a.metric("Total cut (m3)", f"{df['Cut (m3)'].sum():,.1f}")
b.metric("Total fill (m3)", f"{df['Fill (m3)'].sum():,.1f}")
c.metric("Net (cut minus fill)", f"{df['Cut (m3)'].sum() - df['Fill (m3)'].sum():,.1f}")
st.caption("Average end area method. Use shorter spacing on curves and sharp ground changes.")
st.download_button("Download (CSV)", df.to_csv(index=False), "earthwork.csv")
