"""BOQ reconciliation engine: read, clean, check, reconcile and export. No Streamlit code in here."""
import re
from io import BytesIO
import pandas as pd

XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
ITEMNO = {"sl", "sl.", "sl no", "sl no.", "sl. no.", "s.n", "s.n.", "sn", "s.no", "s.no.", "item no", "item no.", "no", "no."}
SKIP = ("total", "subtotal", "sub total", "grand total", "vat", "tax")
_HDR = (["description", "particular", "work item", "item of work"], ["unit", "uom"], ["quantity", "qty"], ["rate", "price"])


def clean_number(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(",", "")
    for w in ("NPR", "Rs.", "Rs", " "):
        text = text.replace(w, "")
    if text in ("", "-", "—", "None", "nan"):
        return None
    neg = text.startswith("(") and text.endswith(")")
    if neg:
        text = text[1:-1]
    m = re.search(r"-?\d+(?:\.\d+)?", text)
    if not m:
        return None
    x = float(m.group())
    return -abs(x) if neg else x


def _num(series):
    return pd.to_numeric(series.map(clean_number), errors="coerce")


# ---------- reading ----------
def header_score(row):
    cells = [str(c).lower() for c in row if c is not None and str(c).strip() and str(c).lower() != "nan"]
    return sum(any(w in c for c in cells for w in words) for words in _HDR)


def find_header_row(rows, limit=40):
    best, idx = 0, 0
    for i, r in enumerate(rows[:limit]):
        s = header_score(r)
        if s > best:
            best, idx = s, i
    return idx if best >= 2 else 0


def best_sheet(xl):
    scores = []
    for s in xl.sheet_names:
        raw = pd.read_excel(xl, sheet_name=s, header=None, dtype=object, nrows=40)
        scores.append(max([header_score(r) for r in raw.values.tolist()] or [0]))
    return scores.index(max(scores))


def read_pdf_rows(file):
    import pdfplumber

    def scan(settings):
        rows, pages = [], []
        with pdfplumber.open(file) as pdf:
            for n, page in enumerate(pdf.pages, 1):
                tables = page.extract_tables(settings) if settings else page.extract_tables()
                for t in tables or []:
                    for r in t or []:
                        if r and any(c is not None and str(c).strip() for c in r):
                            rows.append(list(r)); pages.append(n)
        return rows, pages

    rows, pages = scan(None)
    if len(rows) < 2:
        file.seek(0)
        rows, pages = scan({"vertical_strategy": "text", "horizontal_strategy": "text"})
    return rows, pages


def read_rows(file, kind, sheet=None):
    """Return (rows, pages). rows is a list of lists. pages is only filled for PDFs."""
    file.seek(0)
    if kind == "pdf":
        return read_pdf_rows(file)
    if kind == "csv":
        raw = pd.read_csv(file, header=None, dtype=object, engine="python", on_bad_lines="skip", encoding_errors="replace")
    else:
        raw = pd.read_excel(file, sheet_name=sheet, header=None, dtype=object)
    raw = raw.astype(object).where(raw.notna(), None)
    return raw.values.tolist(), None


def clean_headers(cells):
    out, seen = [], {}
    for i, c in enumerate(cells):
        ok = c is not None and str(c).strip() and str(c).lower() != "nan"
        h = re.sub(r"\s+", " ", str(c)).strip() if ok else f"Column_{i + 1}"
        seen[h] = seen.get(h, 0) + 1
        out.append(h if seen[h] == 1 else f"{h}_{seen[h]}")
    return out


def build_df(rows, header_idx, pages=None):
    """Turn raw rows into a table using the chosen header row. Repeated headers and empty rows are dropped."""
    raw_head = rows[header_idx]
    head = clean_headers(raw_head)
    n = len(head)
    norm = lambda c: re.sub(r"\s+", " ", str(c)).strip().lower() if c is not None else ""
    head_norm = [norm(c) for c in raw_head] + [""] * max(0, n - len(raw_head))
    body = [(i, list(r)) for i, r in enumerate(rows) if i > header_idx]
    if pages is not None and body:
        match = sum(len(r) == n for _, r in body) / len(body)
        if match >= 0.7:                                   # PDF: ignore small tables with a different layout
            body = [(i, r) for i, r in body if len(r) == n]
    data, pg = [], []
    for i, r in body:
        r = (r + [None] * n)[:n]
        if not any(c is not None and str(c).strip() not in ("", "nan", "None") for c in r):
            continue
        if [norm(c) for c in r] == head_norm[:n]:
            continue
        data.append(r)
        pg.append(pages[i] if pages is not None else None)
    df = pd.DataFrame(data, columns=head)
    if pages is not None:
        df["PDF Page"] = pg
    return df


# ---------- column mapping ----------
def _pick(cols, include, exclude=(), used=()):
    for w in include:
        for c in cols:
            n = str(c).lower()
            if c not in used and w in n and not any(x in n for x in exclude):
                return c
    return None


def auto_map(cols):
    cols, used, m = list(cols), set(), {}
    spec = [("desc", ["description", "particular", "work item", "item of work", "name of work"], ()),
            ("qty", ["boq quantity", "quantity", "qty"], ("executed", "remaining", "over", "cumulative", "previous", "this")),
            ("rate", ["rate", "unit price"], ("executed",)),
            ("unit", ["unit", "uom"], ("rate", "price", "cost", "amount")),
            ("amount", ["amount", "total"], ("executed", "remaining", "over")),
            ("executed", ["executed quantity", "executed qty", "executed", "actual", "done"], ())]
    for key, inc, exc in spec:
        c = _pick(cols, inc, exc, used)
        m[key] = c
        if c is not None:
            used.add(c)
    m["itemno"] = next((c for c in cols if c not in used and str(c).strip().lower() in ITEMNO), None)
    free = [c for c in cols if c not in used]
    for key in ("desc", "unit", "qty", "rate"):            # make sure every required field has a column
        if m[key] is None and free:
            m[key] = free.pop(0)
    return m


# ---------- preparing ----------
def prepare_boq(df, m, include_all=False):
    n = len(df)
    txt = lambda col: df[col].fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip().values
    b = pd.DataFrame({"Item No.": txt(m["itemno"]) if m.get("itemno") else [""] * n, "Description": txt(m["desc"]),
                      "Unit": txt(m["unit"]), "BOQ Quantity": _num(df[m["qty"]]).values, "Rate (NPR)": _num(df[m["rate"]]).values})
    b["_stated"] = _num(df[m["amount"]]).values if m.get("amount") else float("nan")
    b["Executed Quantity"] = _num(df[m["executed"]]).fillna(0.0).values if m.get("executed") else 0.0
    desc_low = b["Description"].str.lower()
    is_item = b["Description"].ne("") & b["BOQ Quantity"].gt(0) & ~desc_low.str.startswith(SKIP)
    keep = (b["Description"].ne("") | b["BOQ Quantity"].notna()) if include_all else is_item
    items, excluded = b[keep].copy(), b[~keep & (b["Description"].ne("") | b["BOQ Quantity"].notna())].copy()
    items = items.reset_index(drop=True)
    if not m.get("itemno"):
        items["Item No."] = [str(i + 1) for i in range(len(items))]
    items["BOQ Amount (NPR)"] = items["BOQ Quantity"] * items["Rate (NPR)"]
    stated = items.pop("_stated")
    excluded = excluded.drop(columns=["_stated", "Executed Quantity", "Item No."], errors="ignore")
    order = ["Item No.", "Description", "Unit", "BOQ Quantity", "Rate (NPR)", "BOQ Amount (NPR)", "Executed Quantity"]
    return items[order], excluded.reset_index(drop=True), stated


def run_checks(items, stated):
    out = []
    miss_unit = items[items["Unit"].eq("")]
    bad_rate = items[items["Rate (NPR)"].isna() | items["Rate (NPR)"].le(0)]
    dup = items[items.duplicated(["Description", "Unit"], keep=False)]
    for df_, msg in ((miss_unit, "item(s) have no unit"), (bad_rate, "item(s) have a missing or zero rate"),
                     (dup, "item(s) share the same description and unit (possible duplicates)")):
        if len(df_):
            out.append(("warning", f"{len(df_)} {msg}: " + ", ".join(df_["Item No."].astype(str).head(8)) + (" ..." if len(df_) > 8 else "")))
    if stated.notna().any():
        tol = (stated.abs() * 0.005).clip(lower=1.0)
        wrong = items[stated.notna() & ((items["BOQ Quantity"] * items["Rate (NPR)"] - stated).abs() > tol)]
        if len(wrong):
            out.append(("warning", f"{len(wrong)} item(s) where quantity x rate does not match the stated amount: "
                                   + ", ".join(wrong["Item No."].astype(str).head(8))))
        else:
            out.append(("success", "Quantity x rate matches the stated amount on every item."))
    if not out:
        out.append(("success", "No problems found in the BOQ data."))
    return out


# ---------- reconciling ----------
def _status(r):
    q, e = r["BOQ Quantity"], r["Executed Quantity"]
    if pd.isna(q) or q <= 0:
        return "Review BOQ Quantity"
    if pd.isna(r["Rate (NPR)"]):
        return "Review Rate"
    if e > q + 1e-6:
        return "Over-executed"
    if abs(e - q) <= 1e-6:
        return "Completed"
    return "In Progress" if e > 0 else "Not Started"


def reconcile(edited):
    a = edited.copy().reset_index(drop=True)
    for c in ("BOQ Quantity", "Rate (NPR)", "Executed Quantity"):
        a[c] = _num(a[c])
    a["Executed Quantity"] = a["Executed Quantity"].fillna(0.0)
    a["BOQ Amount (NPR)"] = a["BOQ Quantity"] * a["Rate (NPR)"]
    a["Executed Amount (NPR)"] = a["Executed Quantity"] * a["Rate (NPR)"]
    a["Remaining Quantity"] = (a["BOQ Quantity"] - a["Executed Quantity"]).clip(lower=0)
    a["Over-executed Quantity"] = (a["Executed Quantity"] - a["BOQ Quantity"]).clip(lower=0)
    a["Remaining Amount (NPR)"] = a["Remaining Quantity"] * a["Rate (NPR)"]
    a["Over-executed Amount (NPR)"] = a["Over-executed Quantity"] * a["Rate (NPR)"]
    a["Progress (%)"] = (a["Executed Quantity"] / a["BOQ Quantity"].where(a["BOQ Quantity"] > 0) * 100).fillna(0.0)
    a["Work Status"] = a.apply(_status, axis=1)
    return a


def summarise(a):
    v = a[a["BOQ Quantity"].notna() & a["Rate (NPR)"].notna()]
    total, done, rem = (float(v[c].sum()) for c in ("BOQ Amount (NPR)", "Executed Amount (NPR)", "Remaining Amount (NPR)"))
    kpis = {"Original BOQ value (NPR)": total, "Executed value (NPR)": done, "Remaining BOQ value (NPR)": rem,
            "Over-executed value (NPR)": float(v["Over-executed Amount (NPR)"].sum()), "Overall financial progress (%)": done / total * 100 if total > 0 else 0.0,
            "Total BOQ items": len(a), "Completed items": int((a["Work Status"] == "Completed").sum()),
            "Over-executed items": int((a["Work Status"] == "Over-executed").sum())}
    u = a.groupby("Unit", dropna=False).agg(q=("BOQ Quantity", "sum"), e=("Executed Quantity", "sum"), r=("Remaining Quantity", "sum"),
                                            o=("Over-executed Quantity", "sum"), bv=("BOQ Amount (NPR)", "sum"), ev=("Executed Amount (NPR)", "sum")).reset_index()
    u["p"] = (u["e"] / u["q"].where(u["q"] > 0) * 100).fillna(0.0)
    u.columns = ["Unit", "BOQ Quantity", "Executed Quantity", "Remaining Quantity", "Over-executed Quantity", "BOQ Value (NPR)", "Executed Value (NPR)", "Progress (%)"]
    s = a["Work Status"].value_counts().rename_axis("Work Status").reset_index(name="Number of Items")
    return kpis, u, s


# ---------- export ----------
def style_workbook(wb):
    from openpyxl.styles import Alignment, Font, PatternFill
    for ws in wb.worksheets:
        for c in ws[1]:
            c.font, c.fill, c.alignment = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="13294B"), Alignment(horizontal="center", wrap_text=True)
        for col in ws.columns:
            width = max(len(str(c.value)) if c.value is not None else 0 for c in col[:200])
            ws.column_dimensions[col[0].column_letter].width = min(max(width + 2, 10), 60)
            for c in col[1:]:
                if isinstance(c.value, float):
                    c.number_format = "#,##0.00"
        ws.freeze_panes = "A2"


def build_excel(a, units, status, kpis, excluded):
    out = BytesIO()
    with pd.ExcelWriter(out, engine="openpyxl") as w:
        pd.DataFrame({"Particular": list(kpis), "Value": list(kpis.values())}).to_excel(w, sheet_name="Summary", index=False)
        a.to_excel(w, sheet_name="BOQ Reconciliation", index=False)
        units.to_excel(w, sheet_name="Unit Progress", index=False)
        status.to_excel(w, sheet_name="Work Status", index=False)
        if len(excluded):
            excluded.to_excel(w, sheet_name="Excluded rows", index=False)
        style_workbook(w.book)
    return out.getvalue()


def make_template(sample=False):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "BOQ"
    heads = ["Item No.", "Description", "Unit", "Quantity", "Rate (NPR)", "Amount (NPR)", "Executed Quantity (optional)"]
    ws.append(heads)
    rows = ([["1.1", "Clearing and grubbing", "m2", 5000, 38, None, 5000], ["1.2", "Road cutting, ordinary soil", "m3", 8000, 295, None, 4200],
             ["1.3", "Embankment fill", "m3", 12000, 610, None, 12500], ["2.1", "Granular subbase", "m3", 2500, 3150, None, 0],
             ["2.2", "Crushed stone base", "m3", 1800, 4650, None, 300], ["3.1", "Hume pipe culvert 900 mm", "m", 90, 15400, None, 45],
             ["3.2", "Stone masonry retaining wall", "m3", 600, 12150, None, 180], ["4.1", "Prime coat", "m2", 60000, 98, None, 0]]
            if sample else [["1.1", "Example: Clearing and grubbing", "m2", 5000, 38], ["1.2", "Example: Road cutting", "m3", 8000, 295]])
    n = 60
    for i in range(n):
        r = i + 2
        row = rows[i] if i < len(rows) else [None] * 7
        ws.append(row + [None] * (7 - len(row)))
        ws.cell(r, 6).value = f'=IF(OR(D{r}="",E{r}=""),"",D{r}*E{r})'
        for c in (4, 5, 6, 7):
            ws.cell(r, c).number_format = "#,##0.00"
    t = n + 2
    ws.cell(t, 2).value, ws.cell(t, 6).value = "Total", f"=SUM(F2:F{t - 1})"
    ws.cell(t + 1, 2).value, ws.cell(t + 1, 6).value = "VAT 13%", f"=F{t}*0.13"
    ws.cell(t + 2, 2).value, ws.cell(t + 2, 6).value = "Grand total incl. VAT", f"=F{t}+F{t + 1}"
    for r in range(t, t + 3):
        ws.cell(r, 2).font = Font(bold=True)
        ws.cell(r, 6).number_format = "#,##0.00"
        for c in range(1, 8):
            ws.cell(r, c).fill = PatternFill("solid", fgColor="FFE9A8")
    for c, wd in enumerate([10, 55, 10, 14, 16, 18, 26], 1):
        ws.column_dimensions[chr(64 + c)].width = wd
        ws.cell(1, c).font, ws.cell(1, c).fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="13294B")
    ws.freeze_panes = "A2"
    info = wb.create_sheet("Instructions")
    for line in ("BuildMind AI BOQ template",
                 "1. Fill Item No., Description, Unit, Quantity and Rate (NPR) in row 2 onward. Amount is calculated for you.",
                 "2. Executed Quantity (optional): enter work done so far, or leave blank and enter it in the app.",
                 "3. Keep the header row. Total, VAT and Grand total rows are ignored by the app.",
                 "4. Upload the file on the BOQ Reconciliation page. Edit the VAT rate in the formula if it changes."):
        info.append([line])
    info.column_dimensions["A"].width = 110
    out = BytesIO()
    wb.save(out)
    return out.getvalue()