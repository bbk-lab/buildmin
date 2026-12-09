"""BuildMinAI - small Streamlit helpers shared by the zero-cost tools."""
from __future__ import annotations

from io import BytesIO

import pandas as pd
import streamlit as st

from core.green_io import CRS_KINDS, make_crs

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def publish(top, title, body, slug, extra=None):
    """Print / PDF buttons from your existing core.brand.actions."""
    from core.brand import actions
    if extra is None:
        try:
            return actions(top, title, body, slug)
        except TypeError:
            pass
    return actions(top, title, body, slug, extra=extra)


def xlsx_bytes(sheets: dict) -> bytes:
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        for name, d in sheets.items():
            d.to_excel(xw, index=False, sheet_name=str(name)[:31])
    return buf.getvalue()


def footer():
    st.caption("BuildMinAI | Construction Intelligence Platform. All calculations need engineering review and verification.")


def crs_picker(label: str, key: str, default: int = 0):
    """Coordinate system selector. Returns (crs, text description)."""
    kind = st.selectbox(label, CRS_KINDS, index=default, key=f"{key}_kind")
    p = {}
    if kind == CRS_KINDS[1]:
        p["zone"] = st.selectbox("UTM zone (Nepal: 44 west of 84 E, 45 east of 84 E)", [43, 44, 45, 46], index=1, key=f"{key}_zone")
        desc = f"WGS84 / UTM zone {p['zone']}N"
    elif kind == CRS_KINDS[2]:
        c1, c2 = st.columns(2)
        p["cm"] = c1.selectbox("Central meridian (E)", [81, 84, 87], index=1, key=f"{key}_cm")
        p["ellps"] = c2.selectbox("Ellipsoid", ["evrst30", "WGS84", "GRS80"], key=f"{key}_el", help="evrst30 = Everest 1830")
        d1, d2, d3 = st.columns(3)
        p["dx"] = d1.number_input("dX to WGS84 (m)", value=0.0, format="%.3f", key=f"{key}_dx")
        p["dy"] = d2.number_input("dY to WGS84 (m)", value=0.0, format="%.3f", key=f"{key}_dy")
        p["dz"] = d3.number_input("dZ to WGS84 (m)", value=0.0, format="%.3f", key=f"{key}_dz")
        if p["ellps"] != "WGS84" and not (p["dx"] or p["dy"] or p["dz"]):
            st.warning("No datum shift entered. Results can be hundreds of metres off. Use the official parameters from the Survey Department.")
        desc = f"MUTM {p['cm']} E ({p['ellps']}, shift {p['dx']}, {p['dy']}, {p['dz']})"
    elif kind == CRS_KINDS[3]:
        p["text"] = st.text_input("EPSG code or PROJ string", "EPSG:32644", key=f"{key}_txt")
        desc = p["text"]
    else:
        desc = "WGS84 latitude/longitude (X = longitude, Y = latitude)"
    try:
        return make_crs(kind, **p), desc
    except Exception as err:
        st.error(f"Could not build this coordinate system: {err}")
        st.stop()