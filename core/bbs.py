"""Bar bending schedule engine: shapes, cut lengths, figures, file reading, drafting, drawing reader."""
import base64, html, json, math, re
import pandas as pd
from core.boq import num

COLS = ["Mark", "Member", "Shape", "Dia (mm)", "Nos", "A (mm)", "B (mm)", "C (mm)"]
SHAPES = ["Straight", "L-bar", "U-bar", "Stirrup", "Crank bar", "Circular ring", "Given length"]
LEGEND = {"Straight": "A = length", "L-bar": "A and B = the two legs (outside)", "U-bar": "A = base, B and C = legs",
          "Stirrup": "A and B = outside size of the stirrup", "Crank bar": "A = total length, B = crank height",
          "Circular ring": "A = ring diameter, B = lap length", "Given length": "A = cut length taken from your own BBS"}
# Bend deductions and hook extension as multiples of bar dia. Check against your detailing code (IS 2502 / SP 34).
CFG = {"bend90": 2.0, "bend135": 3.0, "hook_ext": 6.0, "hook_min": 65.0, "crank": 0.42}

PROMPT = ("You are reading a structural plan drawing. List the reinforced concrete members you can see "
          "(beams, columns, slabs, footings) with their labels and sizes. Return ONLY JSON of the form "
          '{"members":[{"type":"beam|column|slab|footing","name":"B1","count":1,"b":230,"h":350,"L":4000,'
          '"Lx":null,"Ly":null,"main_dia":16,"n_top":2,"n_bot":3,"n_bars":null,"stir_dia":8,"stir_spacing":150,'
          '"dia":null,"spacing":null}]}. All sizes in mm. Use null for anything not shown. Do not invent values.')


def cut_length(shape, d, A, B=0, C=0, cfg=CFG):
    A, B, C, d = (float(v or 0) for v in (A, B, C, d))
    b90, b135 = cfg["bend90"] * d, cfg["bend135"] * d
    if shape in ("Straight", "Given length"): L = A
    elif shape == "L-bar": L = A + B - b90
    elif shape == "U-bar": L = A + B + C - 2 * b90
    elif shape == "Stirrup": L = 2 * (A + B) + 2 * max(cfg["hook_ext"] * d, cfg["hook_min"]) - 4 * b90 - 2 * b135
    elif shape == "Crank bar": L = A + 2 * cfg["crank"] * B
    elif shape == "Circular ring": L = math.pi * A + B
    else: L = 0
    return round(max(L, 0))


def shape_svg(shape, A=0, B=0, C=0):
    f = lambda v: f"{float(v or 0):g}"
    g = {"Straight": ('<path d="M10 35H110"/>', [(40, 28, f"A={f(A)}")]),
         "L-bar": ('<path d="M20 10V55H105"/>', [(26, 34, f"A={f(A)}"), (60, 67, f"B={f(B)}")]),
         "U-bar": ('<path d="M38 10V52H108V10"/>', [(4, 34, f"B={f(B)}"), (58, 66, f"A={f(A)}"), (112, 34, f"C={f(C)}")]),
         "Stirrup": ('<path d="M32 14H92V54H32V14L42 24"/>', [(45, 9, f"A={f(A)}"), (96, 38, f"B={f(B)}")]),
         "Crank bar": ('<path d="M5 54H28L48 20H76L96 54H115"/>', [(40, 67, f"A={f(A)}"), (102, 42, f"B={f(B)}")]),
         "Circular ring": ('<circle cx="60" cy="33" r="24"/>', [(40, 36, f"D={f(A)}"), (40, 68, f"lap={f(B)}")]),
         "Given length": ('<path d="M10 35H110"/>', [(30, 28, f"A={f(A)} (as BBS)")])}
    path, labels = g.get(shape, g["Straight"])
    text = "".join(f'<text x="{x}" y="{y}">{t}</text>' for x, y, t in labels)
    return (f'<svg viewBox="0 0 150 72" width="135" height="66" fill="none" stroke="var(--bm-svg-line)" stroke-width="2.5">{path}'
            f'<g fill="var(--bm-svg-text)" stroke="none" font-family="Arial" font-size="9">{text}</g></svg>')


def compute(df, cfg=CFG):
    d = df.copy()
    for c in COLS[3:]:
        d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0)
    d["Mark"], d["Member"] = d["Mark"].fillna("").astype(str), d["Member"].fillna("").astype(str)
    d["Cut length (m)"] = [cut_length(s, x, a, b, c, cfg) / 1000 for s, x, a, b, c in
                           zip(d["Shape"], d["Dia (mm)"], d["A (mm)"], d["B (mm)"], d["C (mm)"])]
    d["Total length (m)"] = d["Cut length (m)"] * d["Nos"]
    d["Weight (kg)"] = (d["Total length (m)"] * d["Dia (mm)"] ** 2 / 162).round(2)
    return d[d["Dia (mm)"] > 0].reset_index(drop=True)


def read_bbs(file):
    """Read a BBS from PDF, Excel or CSV. Lengths become 'Given length' rows (mm)."""
    name = getattr(file, "name", str(file)).lower()
    if name.endswith(".pdf"):
        import pdfplumber
        rows = []
        with pdfplumber.open(file) as pdf:
            for pg in pdf.pages:
                for tb in pg.extract_tables():
                    rows += [["" if c is None else str(c) for c in r] for r in tb]
    else:
        raw = pd.read_csv(file, header=None, dtype=str) if name.endswith(".csv") else pd.read_excel(file, header=None, dtype=str)
        rows = raw.fillna("").values.tolist()
    join = lambda r: " ".join(str(c) for c in r)
    hi = next((i for i, r in enumerate(rows) if re.search(r"dia", join(r), re.I) and re.search(r"nos|no\.|number|qty|length", join(r), re.I)), None)
    if hi is None:
        raise ValueError("No header row with Dia and Nos/Length found. Rename the headers or use manual entry. Scanned PDFs need OCR.")
    head = [str(c).strip() for c in rows[hi]]
    body = [r for r in rows[hi + 1:] if len(r) == len(head) and r != rows[hi] and any(str(c).strip() for c in r)]
    used = set()
    def find(pat):
        for i, h in enumerate(head):
            if i not in used and re.search(pat, h, re.I):
                used.add(i); return i
    ix = {"Dia": find(r"dia|ø|φ"), "Nos": find(r"\bnos\b|no\.? of|number|qty|quantity|pcs"),
          "Len": find(r"cut.*len|length|len"), "Mark": find(r"mark|bar\s*no|^no\.?$|^s\.?\s?n|^id|^sl"),
          "Member": find(r"member|location|element|description")}
    miss = [k for k in ("Dia", "Nos", "Len") if ix[k] is None]
    if miss:
        raise ValueError("Could not find column(s): " + ", ".join(miss))
    col = lambda k: [r[ix[k]] for r in body]
    out = pd.DataFrame({"Dia (mm)": [num(v) for v in col("Dia")], "Nos": [num(v) for v in col("Nos")], "A (mm)": [num(v) for v in col("Len")]})
    if out["A (mm)"].median() < 100:   # lengths given in metres
        out["A (mm)"] *= 1000
    out.insert(0, "Mark", col("Mark") if ix["Mark"] is not None else [str(i + 1) for i in range(len(body))])
    out.insert(1, "Member", col("Member") if ix["Member"] is not None else "")
    out.insert(2, "Shape", "Given length")
    out["B (mm)"] = out["C (mm)"] = 0.0
    out = out[(out["Dia (mm)"] > 0) & (out["Nos"] > 0) & (out["A (mm)"] > 0)].reset_index(drop=True)
    if out.empty:
        raise ValueError("The table was found but no valid bar rows were read.")
    return out[COLS]


def draft_from_members(members, cover=25, lap=40):
    """Draft BBS rows from member data with simple detailing rules. A starting point only."""
    rows = []
    def add(member, shape, d, n, A, B=0, C=0):
        if d and n and A and A > 0:
            rows.append([str(len(rows) + 1), member, shape, d, int(n), round(A), round(B), round(C)])
    for m in members:
        g = lambda k, dflt=0: dflt if m.get(k) is None else m[k]
        name, cnt, t = m.get("name", "M"), int(g("count", 1)), m.get("type", "beam")
        if t in ("beam", "column"):
            L, b, h, d = g("L"), g("b"), g("h"), g("main_dia", 16)
            if t == "beam":
                add(f"{name} top", "Straight", d, g("n_top", 2) * cnt, L)
                add(f"{name} bottom", "Straight", d, g("n_bot", 3) * cnt, L)
            else:
                add(f"{name} vertical", "Straight", d, g("n_bars", 8) * cnt, L + lap * d)
            sp = g("stir_spacing", 150) or 150
            add(f"{name} {'stirrups' if t == 'beam' else 'ties'}", "Stirrup", g("stir_dia", 8),
                (math.ceil(L / sp) + 1) * cnt, b - 2 * cover, h - 2 * cover)
        elif t in ("slab", "footing"):
            Lx, Ly, d, s = g("Lx"), g("Ly"), g("dia", 10), g("spacing", 150) or 150
            add(f"{name} along X", "Straight", d, (math.ceil(Ly / s) + 1) * cnt, Lx - 2 * cover)
            add(f"{name} along Y", "Straight", d, (math.ceil(Lx / s) + 1) * cnt, Ly - 2 * cover)
    return pd.DataFrame(rows, columns=COLS)


def ai_read_drawing(data, media_type, api_key, model="claude-sonnet-5-5"):
    """Send a plan drawing to Claude and return the list of members it can read. Needs: pip install anthropic"""
    import anthropic
    kind = "document" if media_type == "application/pdf" else "image"
    block = {"type": kind, "source": {"type": "base64", "media_type": media_type, "data": base64.b64encode(data).decode()}}
    r = anthropic.Anthropic(api_key=api_key).messages.create(
        model=model, max_tokens=4000, messages=[{"role": "user", "content": [block, {"type": "text", "text": PROMPT}]}])
    txt = "".join(b.text for b in r.content if b.type == "text")
    m = re.search(r"\{.*\}", txt, re.S)
    if not m:
        raise ValueError("The drawing could not be read into members.")
    return json.loads(m.group()).get("members", [])


KW = [("Circular ring", r"\bring|circular tie|spiral"), ("Stirrup", r"stirrup|\bties?\b|\blinks?\b|hoop"),
      ("Crank bar", r"crank|\bbent|bend up"), ("U-bar", r"u-bar|u bar|u-shaped|hairpin"),
      ("L-bar", r"starter|dowel|\bl[- ]?bars?\b|l-shaped|cantilever|anchor"),
      ("Straight", r"straight|\btop\b|bottom|distribution|mesh|vertical|\bmain\b|horizontal|longitudinal|side face")]


def detect_shape(text, rules=()):
    """rules: your own (shape, keyword pattern) pairs, tried before the built-in keywords."""
    for shape, pat in list(rules) + KW:
        m = re.search(pat, text, re.I)
        if m:
            return shape, m.group()
    return "Given length", ""


def solve_dims(shape, d, L, text="", cfg=CFG):
    """Estimate A, B, C so the shape reproduces the given cut length L (mm). Estimates only."""
    b90, b135 = cfg["bend90"] * d, cfg["bend135"] * d
    if shape == "Stirrup":
        S = L - 2 * max(cfg["hook_ext"] * d, cfg["hook_min"]) + 4 * b90 + 2 * b135   # equals 2 x (A + B)
        r = 1.0 if re.search(r"tie|column", text, re.I) else 1.9                     # ties square, beam stirrups taller
        A = S / 2 / (1 + r)
        return round(A), round(r * A), 0
    if shape == "Circular ring":
        return round((L - 300) / math.pi), 300, 0
    if shape == "L-bar":
        B = max(12 * d, 300)
        return round(L + b90 - B), round(B), 0
    if shape == "U-bar":
        B = max(12 * d, 150)
        return round(L + 2 * b90 - 2 * B), round(B), round(B)
    if shape == "Crank bar":
        B = min(max(0.07 * L, 100), 400)
        return round(L - 2 * cfg["crank"] * B), round(B), 0
    return round(L), 0, 0


def analyse_shapes(df, cfg=CFG, rules=()):
    """Detect the shape of every 'Given length' row from its description, keep the cut length unchanged."""
    d = df.copy()
    if "Basis" not in d:
        d["Basis"] = ""
    d["Basis"] = d["Basis"].fillna("").astype(str)
    for i, r in d.iterrows():
        if r["Shape"] != "Given length":
            continue
        text, L, dia = f"{r['Member']} {r['Mark']}", float(r["A (mm)"] or 0), float(r["Dia (mm)"] or 0)
        shape, kw = detect_shape(text, rules)
        if shape == "Given length" or L <= 0 or dia <= 0:
            d.at[i, "Basis"] = "Shape not recognised, set it manually"
            continue
        A, B, C = solve_dims(shape, dia, L, text, cfg)
        if A <= 0:
            d.at[i, "Basis"] = "Dimensions could not be estimated"
            continue
        d.at[i, "Shape"], d.at[i, "A (mm)"], d.at[i, "B (mm)"], d.at[i, "C (mm)"] = shape, A, B, C
        d.at[i, "Basis"] = f"Detected from '{kw}'" + ("" if shape == "Straight" else "; A, B, C estimated from cut length")
    return d


def order_rows(d, by):
    if by == "Diameter":
        return d.sort_values("Dia (mm)", kind="stable").reset_index(drop=True)
    if by == "Shape":
        return d.assign(_s=d["Shape"].map(SHAPES.index)).sort_values("_s", kind="stable").drop(columns="_s").reset_index(drop=True)
    if by == "Member":
        return d.sort_values("Member", kind="stable").reset_index(drop=True)
    return d


def bbs_table(d):
    heads = ["Mark", "Member", "Figure", "Dia (mm)", "Nos", "A (mm)", "B (mm)", "C (mm)", "Cut length (m)", "Total length (m)", "Weight (kg)"]
    rows = "".join(
        f"<tr><td>{html.escape(r['Mark'])}</td><td>{html.escape(r['Member'])}</td>"
        f"<td>{shape_svg(r['Shape'], r['A (mm)'], r['B (mm)'], r['C (mm)'])}<br><small>{html.escape(str(r['Shape']))}</small></td>"
        f"<td>{r['Dia (mm)']:g}</td><td>{r['Nos']:g}</td><td>{r['A (mm)']:g}</td><td>{r['B (mm)']:g}</td><td>{r['C (mm)']:g}</td>"
        f"<td>{r['Cut length (m)']:.3f}</td><td>{r['Total length (m)']:.2f}</td><td>{r['Weight (kg)']:.2f}</td></tr>"
        for _, r in d.iterrows())
    return "<table class='bm-t'><tr>" + "".join(f"<th>{h}</th>" for h in heads) + f"</tr>{rows}</table>"


def report_body(d, info, names):
    cells = "".join(f"<div><span>{html.escape(k)}</span>{html.escape(str(v)) or '-'}</div>" for k, v in info.items())
    s = d.groupby("Dia (mm)")[["Total length (m)", "Weight (kg)"]].sum().round(2).reset_index()
    tot = d["Weight (kg)"].sum()
    sign = "".join(f"<div><b>{html.escape(n) or '&nbsp;'}</b><br>{r}<br>Date: ____________</div>"
                   for n, r in zip(names, ("Prepared by", "Checked by", "Approved by")))
    est = "Basis" in d and d["Basis"].astype(str).str.contains("estimated").any()
    extra = " Shapes marked by automatic analysis have estimated A, B and C that reproduce the cut length given in the source schedule." if est else ""
    note = ("<p style='font-size:12px'>Dimensions are outside-to-outside of the bar. Cut length is the sum of the dimensions less bend "
            "deductions plus hook extensions. Weight = d squared / 162 kg per metre. Verify against the structural drawings." + extra + "</p>")
    return (f"<h2>Report details</h2><div class='bm-info'>{cells}</div><h2>Bar bending schedule</h2>{bbs_table(d)}"
            f"<h2>Summary by diameter</h2>{s.to_html(index=False, border=0, classes='bm-t')}"
            f"<p><b>Total steel: {tot:,.1f} kg ({tot / 1000:,.3f} tonnes)</b></p>{note}<div class='bm-sign'>{sign}</div>")
