"""Site and project control: CPM, delay/EOT, photo metadata, and small SVG charts."""
import base64, html, io, re
from datetime import timedelta
import pandas as pd

NAVY, RED, GRN = "#13294B", "#C0392B", "#1B8A6B"


def cpm(df):
    """Forward and backward pass (finish-to-start links, no lags). Returns (table, project duration)."""
    d = df.dropna(subset=["ID"]).copy()
    d["ID"] = d["ID"].astype(str).str.strip()
    ids = list(d["ID"])
    if len(set(ids)) != len(ids) or "" in ids:
        raise ValueError("Every activity needs a unique ID.")
    dur = dict(zip(ids, pd.to_numeric(d["Duration"], errors="coerce").fillna(0)))
    pred = {}
    for i, p in zip(ids, d["Predecessors"].fillna("").astype(str)):
        pl = [x.strip() for x in re.split(r"[,;]", p) if x.strip()]
        bad = [x for x in pl if x not in dur]
        if bad:
            raise ValueError(f"Activity {i} has an unknown predecessor: {', '.join(bad)}")
        pred[i] = pl
    order, seen = [], set()
    while len(order) < len(ids):
        ready = [i for i in ids if i not in seen and all(p in seen for p in pred[i])]
        if not ready:
            raise ValueError("The predecessors form a loop. Check the links.")
        order += ready
        seen |= set(ready)
    es, ef = {}, {}
    for i in order:
        es[i] = max([ef[p] for p in pred[i]], default=0)
        ef[i] = es[i] + dur[i]
    end = max(ef.values(), default=0)
    ls, lf = {}, {}
    for i in reversed(order):
        succ = [j for j in ids if i in pred[j]]
        lf[i] = min([ls[s] for s in succ], default=end)
        ls[i] = lf[i] - dur[i]
    out = d[["ID", "Activity", "Predecessors"]].copy()
    out["Duration"] = [dur[i] for i in ids]
    for name, m in (("ES", es), ("EF", ef), ("LS", ls), ("LF", lf)):
        out[name] = [m[i] for i in ids]
    out["Float"] = out["LS"] - out["ES"]
    out["Critical"] = out["Float"].abs() < 1e-9
    return out, end


def eot(df):
    """Delay days per event, and de-duplicated totals so overlapping events are not counted twice."""
    d = df.dropna(subset=["Start", "End"]).copy()
    d["Start"], d["End"] = pd.to_datetime(d["Start"]).dt.date, pd.to_datetime(d["End"]).dt.date
    d["Days"] = [(e - s).days + 1 for s, e in zip(d["Start"], d["End"])]
    span = lambda s, e: {s + timedelta(k) for k in range((e - s).days + 1)}
    every, time, cost = set(), set(), set()
    for r in d.itertuples():
        sp = span(r.Start, r.End)
        every |= sp
        if r.Cause in ("Employer", "Neutral") and r.Critical == "Yes":
            time |= sp
        if r.Cause == "Employer" and r.Critical == "Yes" and r.Concurrent == "No":
            cost |= sp
    return d, len(every), len(time), len(cost)


def photo_meta(data):
    """Date taken and GPS (lat, lon) from a photo's EXIF data, if the phone saved them."""
    from PIL import Image
    ex = Image.open(io.BytesIO(data)).getexif()
    when = str(ex.get_ifd(0x8769).get(36867) or ex.get(306) or "")
    gps, lat, lon = ex.get_ifd(0x8825), None, None
    if gps and 2 in gps and 4 in gps:
        conv = lambda v, ref: (float(v[0]) + float(v[1]) / 60 + float(v[2]) / 3600) * (-1 if ref in ("S", "W") else 1)
        lat, lon = conv(gps[2], gps.get(1, "N")), conv(gps[4], gps.get(3, "E"))
    return when, lat, lon


def photo_b64(data, max_px=900):
    from PIL import Image, ImageOps
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    img.thumbnail((max_px, max_px))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def line_svg(labels, series, w=620, h=250):
    """series: {name: (values in %, color)}. NaN values are skipped."""
    L, R, T, B = 40, 10, 14, 34
    n = max(len(labels) - 1, 1)
    X = lambda i: L + (w - L - R) * i / n
    Y = lambda v: T + (h - T - B) * (1 - v / 100)
    grid = "".join(f'<line x1="{L}" x2="{w - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#C9D3E0"/>'
                   f'<text x="4" y="{Y(v) + 3:.1f}" font-size="9">{v}%</text>' for v in range(0, 101, 20))
    xl = "".join(f'<text x="{X(i) - 8:.1f}" y="{h - 18}" font-size="9">{html.escape(str(s))}</text>' for i, s in enumerate(labels))
    lines = ""
    for k, (name, (vals, color)) in enumerate(series.items()):
        pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(vals) if v == v)
        lines += (f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.5"/>'
                  f'<text x="{L + 10 + k * 110}" y="{h - 4}" font-size="10" fill="{color}">{html.escape(name)}</text>')
    return f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w}px" font-family="Arial" fill="{NAVY}">{grid}{xl}{lines}</svg>'


def gantt_svg(c, w=700):
    end, L, rh = max(c["EF"].max(), 1), 170, 20
    X = lambda v: L + (w - L - 10) * v / end
    out = ""
    for k, r in enumerate(c.itertuples()):
        y = 18 + k * rh
        out += (f'<text x="4" y="{y + 11}" font-size="10">{html.escape(str(r.ID))} {html.escape(str(r.Activity))[:24]}</text>'
                f'<rect x="{X(r.ES):.1f}" y="{y}" width="{max(X(r.EF) - X(r.ES), 2):.1f}" height="13" rx="2" fill="{RED if r.Critical else NAVY}"/>')
    h = 30 + rh * len(c)
    out += (f'<text x="{L}" y="10" font-size="9">Day 0</text><text x="{w - 50}" y="10" font-size="9">Day {end:g}</text>'
            f'<text x="{L}" y="{h - 2}" font-size="10" fill="{RED}">Red bars = critical path</text>')
    return f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w}px" font-family="Arial" fill="{NAVY}">{out}</svg>'
