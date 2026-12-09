from core.auth import require_login
require_login()
from core.ui import shell
shell(__file__)
import streamlit as st
from core.calcs import curve_elements, fmt_ch

st.title("Horizontal curve and chainage")
a, b, c = st.columns(3)
radius = a.number_input("Radius R (m)", 10.0, 5000.0, 150.0)
delta = b.number_input("Deflection angle (degrees)", 1.0, 179.0, 42.5)
pi = c.number_input("Chainage of PI (m)", 0.0, 1000000.0, 3450.0)
r = curve_elements(radius, delta, pi)
for k, v in r.items():
    st.write(f"**{k}:** {fmt_ch(v) if k in ('PC', 'PT') else f'{v:,.3f} m'}")
st.caption("Simple circular curve. Chainage is shown as km+metres.")
st.divider()
st.subheader("Chainage converter")
m = st.number_input("Metres", 0.0, 1000000.0, 12345.67)
st.write(f"**{fmt_ch(m)}**")
