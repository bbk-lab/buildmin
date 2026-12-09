from core.auth import require_login
require_login()
from core.ui import shell
shell(__file__)
import html
import streamlit as st
from core.brand import APP_CSS, actions, info_html, sign_html, signatories
from core.site import photo_meta, photo_b64

st.markdown(APP_CSS, unsafe_allow_html=True)
st.title("Site photo log")
top = st.container()
a, b = st.columns(2)
project = a.text_input("Project", "")
area = b.text_input("Section / chainage", "")
files = st.file_uploader("Photos (JPG or PNG). Phone photos with location on carry date and GPS.", type=["jpg", "jpeg", "png"], accept_multiple_files=True)
cells = ""
for i, f in enumerate(files or []):
    data = f.getvalue()
    when, lat, lon = photo_meta(data)
    gps = f"{lat:.5f}, {lon:.5f}" if lat is not None else "No GPS in photo"
    c1, c2 = st.columns([1, 2])
    c1.image(data, width=220)
    cap = c2.text_input("Caption", f.name, key=f"cap{i}")
    loc = c2.text_input("Location / chainage", area, key=f"loc{i}")
    c2.caption(f"Taken: {when or 'date not in photo'} | GPS: {gps}")
    cells += (f"<div><img src='{photo_b64(data)}'><p><b>{html.escape(cap)}</b><br>{html.escape(loc)}<br>"
              f"<span style='color:#51627C'>{html.escape(when or 'Date not available')} | {gps}</span></p></div>")
if not files:
    st.info("Upload photos to build the log."); st.stop()
names = signatories()
style = "<style>.ph{display:grid;grid-template-columns:1fr 1fr;gap:12px}.ph div{break-inside:avoid;border:1px solid #C9D3E0;padding:6px;font-size:12px}.ph img{width:100%}</style>"
body = info_html({"Project": project, "Section": area, "Photos": len(files)}) + "<h2>Photographs</h2>" + style + f"<div class='ph'>{cells}</div>" + sign_html(names)
actions(top, "Site Photo Log", body, "photo_log")
