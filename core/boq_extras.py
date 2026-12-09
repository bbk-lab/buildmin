"""BuildMinAI - extras for the BOQ Reconciliation page.

* detailed_sample_xlsx()  : realistic multi-bill sample BOQ (headings, sub-totals, VAT, grand total)
* control_total()         : checks the user's own BOQ total (with / without VAT) against the items read
* print_table()           : print-friendly progress table (amounts, progress bar, status)
* build_docx()            : landscape A4 Word report with repeating table headers and page numbers
"""
from __future__ import annotations

import numbers
from io import BytesIO

import pandas as pd

try:
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    HAS_DOCX = True
except ImportError:  # pip install python-docx
    HAS_DOCX = False

DEFAULT_VAT = 13.0  # Nepal VAT (%)
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
TOLERANCE = 1.0  # NPR, allowed rounding difference

# --------------------------------------------------------------------------------------
# 1. DETAILED SAMPLE BOQ
# --------------------------------------------------------------------------------------
# (item no, description, unit, BOQ qty, rate NPR, executed qty)
_BILLS = [
    ("1", "EARTHWORK AND SITE PREPARATION", [
        ("1.1", "Site clearing and grubbing, including disposal", "m2", 2400, 85, 2400),
        ("1.2", "Excavation in ordinary soil for foundations", "m3", 640, 520, 655),
        ("1.3", "Excavation in soft rock", "m3", 120, 1150, 120),
        ("1.4", "Backfilling with selected excavated material", "m3", 380, 310, 300),
        ("1.5", "Anti-termite treatment to foundation", "m2", 850, 95, 850),
    ]),
    ("2", "CONCRETE WORKS", [
        ("2.1", "PCC 1:3:6 (M10) blinding, 75 mm thick", "m3", 48, 11800, 48),
        ("2.2", "RCC M20 in footings and columns", "m3", 210, 16800, 168),
        ("2.3", "RCC M20 in beams and slabs", "m3", 185, 17200, 92.5),
        ("2.4", "Reinforcement Fe500D, cutting, bending and placing", "kg", 38500, 142, 27300),
        ("2.5", "Formwork and shuttering for RCC", "m2", 1850, 980, 1320),
    ]),
    ("3", "MASONRY WORKS", [
        ("3.1", "Brick masonry 230 mm thick in CM 1:6", "m3", 260, 14500, 130),
        ("3.2", "Brick masonry 115 mm thick in CM 1:4", "m2", 540, 2150, 270),
        ("3.3", "Sand filling in plinth", "m3", 150, 3200, 0),
    ]),
    ("4", "FINISHING WORKS", [
        ("4.1", "Cement plaster 12 mm thick in CM 1:4", "m2", 2900, 480, 870),
        ("4.2", "Vitrified tile flooring, 600 x 600 mm", "m2", 820, 3100, 0),
        ("4.3", "Internal emulsion paint, two coats", "m2", 3400, 215, 0),
        ("4.4", "Exterior weatherproof paint, two coats", "m2", 1600, 290, 0),
    ]),
    ("5", "DOORS AND WINDOWS", [
        ("5.1", "Flush door shutters with frame and fittings", "nos", 24, 18500, 0),
        ("5.2", "Aluminium sliding windows with glass", "m2", 96, 9800, 0),
    ]),
    ("6", "ELECTRICAL AND SANITARY (LUMP SUM)", [
        ("6.1", "Electrical conduit, wiring and fixtures", "LS", 1, 1250000, 0.3),
        ("6.2", "Sanitary and plumbing installation", "LS", 1, 980000, 0),
    ]),
]


def _sample_lines():
    lines, grand = [], 0.0
    for no, title, items in _BILLS:
        lines.append(("head", no, title))
        bill = 0.0
        for item_no, desc, unit, qty, rate, done in items:
            amt = round(qty * rate, 2)
            bill += amt
            lines.append(("item", item_no, desc, unit, qty, rate, amt, done))
        lines.append(("sub", f"Sub-total - Bill {no}", round(bill, 2)))
        grand += bill
    return lines, round(grand, 2)


def sample_totals(vat_pct: float = DEFAULT_VAT) -> dict:
    """Totals printed at the bottom of the detailed sample, used to pre-fill the total check."""
    _, sub = _sample_lines()
    vat = round(sub * vat_pct / 100, 2)
    return {"subtotal": sub, "vat": vat, "grand": round(sub + vat, 2)}


def detailed_sample_xlsx(vat_pct: float = DEFAULT_VAT) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    lines, sub = _sample_lines()
    t = sample_totals(vat_pct)
    wb = Workbook()
    ws = wb.active
    ws.title = "Detailed BOQ"
    ws.append(["Item No.", "Description", "Unit", "BOQ Quantity", "Rate (NPR)", "Amount (NPR)", "Executed Quantity"])
    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F3864")
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = border

    def put(values, bold=False, fill=None):
        ws.append(values)
        for c in ws[ws.max_row]:
            c.border = border
            c.font = Font(bold=bold)
            if fill:
                c.fill = PatternFill("solid", fgColor=fill)
            if c.column in (4, 5, 6, 7):
                c.number_format = "#,##0.00"

    for ln in lines:
        if ln[0] == "head":
            put([ln[1], ln[2], None, None, None, None, None], True, "D9E2F3")
        elif ln[0] == "item":
            put(list(ln[1:7]) + [ln[7]])
        else:
            put([None, ln[1], None, None, None, ln[2], None], True, "F2F2F2")
    put([None, "TOTAL (excluding VAT)", None, None, None, t["subtotal"], None], True, "FFF2CC")
    put([None, f"VAT @ {vat_pct:g}%", None, None, None, t["vat"], None], True, "FFF2CC")
    put([None, "GRAND TOTAL (including VAT)", None, None, None, t["grand"], None], True, "FFE699")
    for col, w in zip("ABCDEFG", (10, 58, 8, 15, 14, 18, 18)):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "A2"
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


# --------------------------------------------------------------------------------------
# 2. TOTAL CHECK (control total)
# --------------------------------------------------------------------------------------
def control_total(items_value, entered, includes_vat=True, vat_pct=DEFAULT_VAT, contingency_pct=0.0,
                  other_additions=0.0, tol=TOLERANCE) -> dict:
    """Compare the user's printed BOQ total with the total rebuilt from the BOQ items."""
    sub = round(float(items_value or 0), 2)
    cont = round(sub * float(contingency_pct) / 100, 2)
    other = round(float(other_additions or 0), 2)
    before_vat = round(sub + cont + other, 2)
    vat = round(before_vat * float(vat_pct) / 100, 2)
    with_vat = round(before_vat + vat, 2)
    expected = with_vat if includes_vat else before_vat
    entered = round(float(entered or 0), 2)
    diff = round(entered - expected, 2)
    pct = (diff / expected * 100) if expected else 0.0
    status = "matched" if abs(diff) <= tol else ("higher" if diff > 0 else "lower")
    hint = ""
    if status != "matched":
        alternatives = {
            "the total before VAT": before_vat if includes_vat else with_vat,
            "the item sub-total only (no contingency or other additions)": sub,
            "the item sub-total plus VAT (no contingency or other additions)": round(sub * (1 + vat_pct / 100), 2),
        }
        for label, value in alternatives.items():
            if abs(entered - value) <= tol:
                hint = f"Your figure matches {label}. Check the VAT setting, contingency and other additions above."
                break
    return {"subtotal": sub, "contingency_pct": float(contingency_pct), "contingency": cont, "other": other,
            "before_vat": before_vat, "vat_pct": float(vat_pct), "vat": vat, "with_vat": with_vat,
            "includes_vat": bool(includes_vat), "entered": entered, "expected": expected, "diff": diff,
            "diff_pct": pct, "status": status, "hint": hint}


def control_table(c: dict) -> pd.DataFrame:
    rows = [
        ("BOQ items total (calculated)", c["subtotal"]),
        (f"Contingency ({c['contingency_pct']:g}%)", c["contingency"]),
        ("Other additions / provisional sums", c["other"]),
        ("Total before VAT", c["before_vat"]),
        (f"VAT ({c['vat_pct']:g}%)", c["vat"]),
        ("Total including VAT", c["with_vat"]),
        ("Total entered by you (" + ("incl. VAT" if c["includes_vat"] else "excl. VAT") + ")", c["entered"]),
        ("Difference (entered - calculated)", c["diff"]),
    ]
    out = pd.DataFrame({"Particular": [r[0] for r in rows], "Amount (NPR)": [f"{r[1]:,.2f}" for r in rows]})
    result = {"matched": "Matched", "higher": "Entered total is HIGHER", "lower": "Entered total is LOWER"}[c["status"]]
    out.loc[len(out)] = ["Result", result]
    return out


# --------------------------------------------------------------------------------------
# 3. PRINT-FRIENDLY TABLES
# --------------------------------------------------------------------------------------
def _fmt(v, dec: int = 2) -> str:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, numbers.Integral):
        return f"{int(v):,}"
    if isinstance(v, numbers.Real):
        return f"{float(v):,.{dec}f}"
    return str(v)


def fmt_df(df: pd.DataFrame) -> pd.DataFrame:
    return df.apply(lambda col: col.map(_fmt)) if len(df) else df.astype(str)


def bar(pct, width: int = 10) -> str:
    try:
        p = min(max(float(pct), 0.0), 100.0)
    except (TypeError, ValueError):
        p = 0.0
    n = int(round(p / 100 * width))
    return "█" * n + "░" * (width - n)


_PRINT_COLS = ["Item No.", "Description", "Unit", "BOQ Quantity", "Executed Quantity", "Remaining Quantity",
               "Rate (NPR)", "BOQ Amount (NPR)", "Executed Amount (NPR)", "Remaining Amount (NPR)",
               "Progress (%)", "Work Status"]


def print_table(analysis: pd.DataFrame) -> pd.DataFrame:
    """Item-wise progress for printing. Only columns that exist in `analysis` are used."""
    cols = [c for c in _PRINT_COLS if c in analysis.columns]
    out = analysis[cols].copy()
    if "Progress (%)" in out.columns:
        prog = out["Progress (%)"]
        out.insert(cols.index("Progress (%)") + 1, "Progress", prog.map(bar))
        out["Progress (%)"] = prog.map(lambda v: _fmt(v, 1))
    for c in out.columns:
        if c not in ("Progress", "Progress (%)"):
            out[c] = out[c].map(_fmt)
    return out.reset_index(drop=True)


# --------------------------------------------------------------------------------------
# 4. WORD REPORT (landscape A4, repeating headers, page numbers)
# --------------------------------------------------------------------------------------
def _shade(cell, fill: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def _row_flags(row, header: bool = False):
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:cantSplit"))
    if header:
        tr_pr.append(OxmlElement("w:tblHeader"))  # repeat header row on every printed page


def _page_field(paragraph, instr: str):
    run = paragraph.add_run()
    for kind, text in (("begin", None), (None, instr), ("end", None)):
        if kind:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        run._r.append(el)
    run.font.size = Pt(8)


_STATUS_FILL = (("over", "F8CBAD"), ("review", "FFE699"), ("complete", "C6E0B4"), ("not started", "EDEDED"))


def _add_table(doc, df, width_cm, weights=None, size=8, right=(), status_col=None):
    df = df.astype(str)
    table = doc.add_table(rows=1, cols=len(df.columns))
    table.style = "Table Grid"
    table.autofit = False
    weights = weights or {}
    w = [weights.get(c, 1.6) for c in df.columns]
    cm = [width_cm * x / sum(w) for x in w]
    head = table.rows[0]
    _row_flags(head, header=True)
    for j, name in enumerate(df.columns):
        cell = head.cells[j]
        cell.width = Cm(cm[j])
        _shade(cell, "1F3864")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(name)
        r.bold = True
        r.font.size = Pt(size)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for _, rec in df.iterrows():
        row = table.add_row()
        _row_flags(row)
        for j, name in enumerate(df.columns):
            cell = row.cells[j]
            cell.width = Cm(cm[j])
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            if name in right:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            r = p.add_run(rec[name])
            r.font.size = Pt(size)
            if name == "Progress":
                r.font.name = "Consolas"
            if name == status_col:
                low = rec[name].lower()
                for key, fill in _STATUS_FILL:
                    if key in low:
                        _shade(cell, fill)
                        break
    return table


def build_docx(title, info, kpis, control, analysis, units, status, signers=("Prepared by", "Checked by", "Approved by")) -> bytes:
    if not HAS_DOCX:
        raise RuntimeError("python-docx is not installed. Add 'python-docx' to requirements.txt.")
    doc = Document()
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.LANDSCAPE
    sec.page_width, sec.page_height = Cm(29.7), Cm(21.0)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Cm(1.5))
    width = 26.7
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(10)

    foot = sec.footer.paragraphs[0]
    foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = foot.add_run("BuildMinAI | Construction Intelligence Platform  -  Page ")
    r.font.size = Pt(8)
    _page_field(foot, " PAGE ")
    r = foot.add_run(" of ")
    r.font.size = Pt(8)
    _page_field(foot, " NUMPAGES ")

    h = doc.add_paragraph()
    run = h.add_run(title)
    run.bold, run.font.size, run.font.color.rgb = True, Pt(20), RGBColor(0x1F, 0x38, 0x64)
    for k, v in info.items():
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.add_run(f"{k}: ").bold = True
        p.add_run(str(v) if str(v).strip() else "-")

    def heading(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before, p.paragraph_format.keep_with_next = Pt(12), True
        r = p.add_run(text)
        r.bold, r.font.size, r.font.color.rgb = True, Pt(13), RGBColor(0x1F, 0x38, 0x64)

    heading("Financial summary")
    kdf = pd.DataFrame({"Particular": list(kpis), "Value": [_fmt(v) if not isinstance(v, str) else v for v in kpis.values()]})
    _add_table(doc, kdf, 14, {"Particular": 3, "Value": 1.6}, 9, right=("Value",))
    if control:
        heading("BOQ total verification")
        _add_table(doc, control_table(control), 14, {"Particular": 3, "Amount (NPR)": 1.6}, 9, right=("Amount (NPR)",))

    doc.add_page_break()
    heading("Item-wise work progress")
    pt = print_table(analysis)
    num_cols = tuple(c for c in pt.columns if c not in ("Item No.", "Description", "Unit", "Progress", "Work Status"))
    _add_table(doc, pt, width, {"Item No.": 1, "Description": 5.5, "Unit": 0.9, "Progress": 2.4, "Work Status": 2.2,
                                "Progress (%)": 1.3}, 7.5, right=num_cols, status_col="Work Status")
    heading("Unit-wise progress")
    u = fmt_df(units)
    _add_table(doc, u, width * 0.7, size=8, right=tuple(c for c in u.columns if c != u.columns[0]))
    heading("Work status summary")
    s = fmt_df(status)
    _add_table(doc, s, width * 0.5, size=8, right=tuple(c for c in s.columns if c != s.columns[0]))

    doc.add_paragraph()
    sig = doc.add_table(rows=1, cols=len(signers))
    sig.autofit = False
    for j, label in enumerate(signers):
        cell = sig.rows[0].cells[j]
        cell.width = Cm(width / len(signers))
        cell.text = ""
        cell.paragraphs[0].add_run("\n\n\n______________________________\n" + label).font.size = Pt(9)
    note = doc.add_paragraph()
    nr = note.add_run("All quantities and calculations need engineering review and verification.")
    nr.italic, nr.font.size = True, Pt(8)
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def manual_xlsx(df: pd.DataFrame) -> bytes:
    """Turns the items a user typed (Item No., Description, Unit, BOQ Quantity, Rate) into a BOQ workbook
    with the same headers as the samples, so it goes through the normal reading pipeline."""
    d = df.reset_index(drop=True)
    qty = pd.to_numeric(d["BOQ Quantity"], errors="coerce").fillna(0.0)
    rate = pd.to_numeric(d["Rate (NPR)"], errors="coerce").fillna(0.0)
    nos = d["Item No."].fillna("").astype(str).str.strip().tolist()
    out = pd.DataFrame({
        "Item No.": [x if x else str(i) for i, x in enumerate(nos, 1)],
        "Description": d["Description"].fillna("").astype(str).str.strip(),
        "Unit": d["Unit"].fillna("").astype(str).str.strip(),
        "BOQ Quantity": qty, "Rate (NPR)": rate, "Amount (NPR)": (qty * rate).round(2), "Executed Quantity": 0.0})
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        out.to_excel(xw, index=False, sheet_name="My BOQ")
    return buf.getvalue()