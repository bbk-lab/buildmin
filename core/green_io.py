"""BuildMinAI - file and coordinate tools for the zero-cost tier (pyproj, ezdxf, python-docx - all free/open source)."""
from __future__ import annotations

import io
import math
import re
from xml.sax.saxutils import escape

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------------------
# Coordinates
# --------------------------------------------------------------------------------------
CRS_KINDS = ["WGS84 latitude/longitude", "WGS84 UTM", "Nepal MUTM (enter datum parameters)", "Custom EPSG code or PROJ string"]


def utm_zone_for(lon: float) -> int:
    return int((lon + 180) // 6) + 1


def make_crs(kind, zone=44, cm=84, ellps="evrst30", dx=0.0, dy=0.0, dz=0.0, text="EPSG:4326"):
    from pyproj import CRS
    if kind == CRS_KINDS[0]:
        return CRS.from_epsg(4326)
    if kind == CRS_KINDS[1]:
        return CRS.from_epsg(32600 + int(zone))
    if kind == CRS_KINDS[2]:
        return CRS.from_proj4(f"+proj=tmerc +lat_0=0 +lon_0={cm} +k=0.9999 +x_0=500000 +y_0=0 +ellps={ellps} "
                              f"+towgs84={dx},{dy},{dz},0,0,0,0 +units=m +no_defs")
    return CRS.from_user_input(text.strip())


def transform_points(xs, ys, crs_in, crs_out):
    """Returns converted x, y and the round-trip error in metres (approximate for geographic input)."""
    from pyproj import Transformer
    xs, ys = np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)
    fwd = Transformer.from_crs(crs_in, crs_out, always_xy=True)
    back = Transformer.from_crs(crs_out, crs_in, always_xy=True)
    ox, oy = fwd.transform(xs, ys)
    bx, by = back.transform(ox, oy)
    if crs_in.is_geographic:
        err = np.hypot((bx - xs) * 111320 * np.cos(np.radians(ys)), (by - ys) * 110574)
    else:
        err = np.hypot(bx - xs, by - ys)
    return np.asarray(ox), np.asarray(oy), err


def dd_to_dms(dd: float):
    sign = -1 if dd < 0 else 1
    a = abs(dd)
    d = int(a)
    m = int((a - d) * 60)
    s = round((a - d - m / 60) * 3600, 4)
    if s >= 60:
        s, m = 0.0, m + 1
    if m >= 60:
        m, d = 0, d + 1
    return sign, d, m, s


def dms_to_dd(sign: int, d: float, m: float, s: float) -> float:
    return sign * (abs(d) + m / 60 + s / 3600)


# --------------------------------------------------------------------------------------
# DXF and KML
# --------------------------------------------------------------------------------------
def _layer(code, fallback):
    c = re.sub(r"[^A-Za-z0-9_-]", "_", str(code or "").strip())[:31]
    return c or fallback


def build_dxf(pts: pd.DataFrame, text_h=0.5, connect=False, closed=False, layer_from_code=False, show_elev=True) -> bytes:
    """pts columns: name, x, y, z (optional), code (optional)."""
    import ezdxf
    doc = ezdxf.new("R2010")
    doc.header["$PDMODE"], doc.header["$PDSIZE"] = 35, text_h * 0.8
    msp = doc.modelspace()
    for layer, color in (("POINTS", 1), ("POINT_NO", 3), ("ELEVATION", 5), ("LINE", 7)):
        doc.layers.add(layer, color=color)
    coords = []
    for _, r in pts.iterrows():
        x, y = float(r["x"]), float(r["y"])
        z = float(r["z"]) if "z" in pts.columns and pd.notna(r["z"]) else 0.0
        lay = _layer(r.get("code"), "POINTS") if layer_from_code else "POINTS"
        if lay not in doc.layers:
            doc.layers.add(lay)
        coords.append((x, y, z))
        msp.add_point((x, y, z), dxfattribs={"layer": lay})
        if pd.notna(r.get("name")) and str(r.get("name")).strip():
            msp.add_text(str(r["name"]), dxfattribs={"height": text_h, "layer": "POINT_NO"}).set_placement((x + text_h * 0.6, y + text_h * 0.6))
        if show_elev and "z" in pts.columns and pd.notna(r["z"]):
            msp.add_text(f"{z:.3f}", dxfattribs={"height": text_h * 0.8, "layer": "ELEVATION"}).set_placement((x + text_h * 0.6, y - text_h * 1.4))
    if connect and len(coords) > 1:
        msp.add_polyline3d(coords, close=closed, dxfattribs={"layer": "LINE"})
    buf = io.StringIO()
    doc.write(buf)
    return buf.getvalue().encode("utf-8")


def build_kml(pts: pd.DataFrame, name="BuildMinAI points", connect=False, closed=False) -> bytes:
    """pts columns: name, lon, lat, z (optional), desc (optional)."""
    parts = ['<?xml version="1.0" encoding="UTF-8"?>', '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>', f"<name>{escape(name)}</name>"]
    coords = []
    for _, r in pts.iterrows():
        z = float(r["z"]) if "z" in pts.columns and pd.notna(r["z"]) else 0.0
        c = f"{float(r['lon']):.8f},{float(r['lat']):.8f},{z:.3f}"
        coords.append(c)
        desc = escape(str(r.get("desc", "") or ""))
        parts.append(f"<Placemark><name>{escape(str(r.get('name', '')))}</name><description>{desc}</description>"
                     f"<Point><coordinates>{c}</coordinates></Point></Placemark>")
    if connect and len(coords) > 1:
        line = coords + ([coords[0]] if closed else [])
        parts.append(f"<Placemark><name>Line</name><LineString><tessellate>1</tessellate><coordinates>{' '.join(line)}</coordinates></LineString></Placemark>")
    parts.append("</Document></kml>")
    return "\n".join(parts).encode("utf-8")


# --------------------------------------------------------------------------------------
# BIM Execution Plan (Word)
# --------------------------------------------------------------------------------------
BIM_USES = ["Design authoring and coordination", "Clash detection", "Quantity take-off (5D)", "4D construction sequencing",
            "Existing conditions / reality capture", "Code and model checking", "Site utilization planning", "As-built model",
            "Facility management handover (COBie)"]
DEFAULT_ROLES = pd.DataFrame([("BIM Manager", "", "", "Owns this plan, model audits, issues coordination reports"),
                              ("Information Manager", "", "", "Runs the common data environment and access rights"),
                              ("Discipline lead - Architecture", "", "", "Architectural model and information exchange"),
                              ("Discipline lead - Structure", "", "", "Structural model, schedules and quantities"),
                              ("Discipline lead - MEP", "", "", "Services model and clash resolution")],
                             columns=["Role", "Organisation", "Name", "Responsibility"])
DEFAULT_LOD = pd.DataFrame([("Concept", "LOD 100 / low detail", "Massing, area statement"),
                            ("Detailed design", "LOD 300", "Coordinated discipline models, drawings, quantities"),
                            ("Construction", "LOD 350-400", "Shop-level models for fabrication items"),
                            ("Handover", "LOD 500 / as-built", "As-built model and asset data")],
                           columns=["Stage", "Level of development", "Main deliverables"])


def build_bep_docx(d: dict) -> bytes:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Cm(2.0))
    doc.styles["Normal"].font.name, doc.styles["Normal"].font.size = "Calibri", Pt(10.5)
    navy = RGBColor(0x1F, 0x38, 0x64)

    def para(text="", bold=False, size=None, color=None, align=None, italic=False):
        p = doc.add_paragraph()
        r = p.add_run(text)
        r.bold, r.italic = bold, italic
        if size:
            r.font.size = Pt(size)
        if color:
            r.font.color.rgb = color
        if align:
            p.alignment = align
        return p

    def heading(n, text):
        p = para(f"{n}. {text}", True, 13, navy)
        p.paragraph_format.space_before, p.paragraph_format.keep_with_next = Pt(14), True

    def shade(cell, fill):
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear"), shd.set(qn("w:color"), "auto"), shd.set(qn("w:fill"), fill)
        cell._tc.get_or_add_tcPr().append(shd)

    def table(df, widths=None):
        df = df.fillna("").astype(str)
        t = doc.add_table(rows=1, cols=len(df.columns))
        t.style = "Table Grid"
        for j, c in enumerate(df.columns):
            cell = t.rows[0].cells[j]
            shade(cell, "1F3864")
            run = cell.paragraphs[0].add_run(c)
            run.bold, run.font.size, run.font.color.rgb = True, Pt(9.5), RGBColor(255, 255, 255)
        t.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        for _, rec in df.iterrows():
            row = t.add_row()
            for j, c in enumerate(df.columns):
                row.cells[j].paragraphs[0].add_run(rec[c]).font.size = Pt(9.5)
        doc.add_paragraph()

    def bullets(items):
        for i in items:
            doc.add_paragraph(str(i), style="List Bullet")

    para("BIM EXECUTION PLAN", True, 22, navy, WD_ALIGN_PARAGRAPH.LEFT)
    para(d["project"] or "Project name", True, 15)
    para(f"Revision {d['version']}  |  {d['date']}", italic=True)
    doc.add_paragraph()
    table(pd.DataFrame({"Item": ["Project no.", "Location", "Client / employer", "Prepared by", "Contract / delivery method"],
                        "Detail": [d["project_no"], d["location"], d["client"], d["author"], d["delivery"]]}))
    heading(1, "Project information and BIM objectives")
    para(d["objectives"] or "-")
    para("BIM uses on this project:", True)
    bullets(d["uses"] or ["-"])
    heading(2, "Roles and responsibilities")
    table(d["roles"])
    heading(3, "Level of development and information deliverables")
    table(d["lod"])
    heading(4, "Standards, software and exchange formats")
    table(pd.DataFrame({"Item": ["Standards followed", "Authoring software", "Open exchange format", "Model units", "Coordinate system and origin"],
                        "Detail": [d["standards"], d["software"], d["ifc"], d["units"], d["origin"]]}))
    heading(5, "Common data environment and file naming")
    para(f"CDE: {d['cde'] or '-'}")
    para("Information states: Work in progress, Shared, Published, Archive.")
    para(f"File naming convention: {d['naming'] or '-'}")
    heading(6, "Coordination and model quality assurance")
    para(f"Coordination meeting frequency: {d['meeting']}.  Clash detection frequency: {d['clash_freq']}.  Clash tolerance: {d['tolerance']}.")
    para("Model checks before each issue:", True)
    bullets(d["qa"] or ["-"])
    heading(7, "Handover and as-built information")
    para(d["handover"] or "-")
    heading(8, "Risks and security")
    para(d["risks"] or "-")
    doc.add_paragraph()
    t = doc.add_table(rows=1, cols=3)
    for j, label in enumerate(("Prepared by", "Checked by", "Approved by")):
        t.rows[0].cells[j].paragraphs[0].add_run("\n\n\n____________________\n" + label).font.size = Pt(9.5)
    para("Draft for project team review. Adapt to the contract's employer's information requirements.", italic=True, size=8.5)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()