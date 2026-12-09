"""BuildMinAI - calculation engines for the nine zero-cost tools (pure Python + pandas, no services)."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd


def fmt_ch(ch: float) -> str:
    ch = float(ch)
    km = int(ch // 1000)
    return f"{km}+{ch - km * 1000:07.3f}"


def _num(d: pd.DataFrame, c: str) -> pd.Series:
    return pd.to_numeric(d[c], errors="coerce") if c in d.columns else pd.Series(np.nan, index=d.index)


# ======================================================================================
# 1. VERTICAL CURVE AND SUPERELEVATION
# ======================================================================================
def ssd(v_kmh, t=2.5, f=0.35, grade_pct=0.0):
    """Stopping sight distance (m): 0.278 V t + V^2 / (254 (f + G/100))."""
    return 0.278 * v_kmh * t + v_kmh ** 2 / (254 * (f + grade_pct / 100))


def min_curve_length(A, S, kind, h1=1.2, h2=0.15, H=0.75, alpha_deg=1.0):
    """Minimum vertical curve length (m) for sight distance S. A = algebraic grade difference (%)."""
    A = abs(A)
    if A == 0:
        return 0.0
    if kind == "crest":
        L = A * S ** 2 / (100 * (math.sqrt(2 * h1) + math.sqrt(2 * h2)) ** 2)
        if L < S:
            L = 2 * S - 200 * (math.sqrt(h1) + math.sqrt(h2)) ** 2 / A
    else:
        k = H + S * math.tan(math.radians(alpha_deg))
        L = A * S ** 2 / (200 * k)
        if L < S:
            L = 2 * S - 200 * k / A
    return max(L, 0.0)


def vertical_curve(pvi_ch, pvi_rl, g1, g2, L, step=10.0):
    """Symmetrical parabolic vertical curve. Grades in %, lengths in m."""
    if L <= 0:
        raise ValueError("Curve length must be greater than zero.")
    A = g2 - g1
    pvc, pvt = pvi_ch - L / 2, pvi_ch + L / 2
    rl_pvc = pvi_rl - g1 / 100 * L / 2
    rl_pvt = pvi_rl + g2 / 100 * L / 2
    rl_at = lambda x: rl_pvc + g1 / 100 * x + A / (200 * L) * x * x
    xs = {0.0, float(L)}
    k = math.ceil(pvc / step) * step
    while k < pvt:
        xs.add(round(k - pvc, 6))
        k += step
    tp = None
    if A != 0:
        xt = -g1 * L / A
        if 0 < xt < L:
            xs.add(round(xt, 6))
            tp = (pvc + xt, rl_at(xt))
    rows = []
    for x in sorted(xs):
        tan = rl_pvc + g1 / 100 * x
        cur = rl_at(x)
        rows.append({"Chainage": fmt_ch(pvc + x), "Chainage (m)": round(pvc + x, 3), "x from PVC (m)": round(x, 3),
                     "Grade (%)": round(g1 + A * x / L, 4), "Tangent RL": round(tan, 3),
                     "Curve RL": round(cur, 3), "Offset (m)": round(cur - tan, 3)})
    return {"A": A, "kind": "straight" if A == 0 else ("crest" if A < 0 else "sag"), "K": L / abs(A) if A else float("inf"),
            "pvc": pvc, "pvt": pvt, "rl_pvc": rl_pvc, "rl_pvt": rl_pvt, "E": abs(A) * L / 800, "tp": tp,
            "table": pd.DataFrame(rows)}


def superelevation(V, R, e_max, f_max, width, camber, rel_grad_n):
    """IRC-style superelevation: e = V^2/(225 R) (75 % of speed), limited to e_max; friction check at full speed.
    Percentages are passed as decimals (0.07 = 7 %). Runoff length from the relative edge gradient 1 in N."""
    e_req = V ** 2 / (225 * R)
    e_prov = max(min(e_req, e_max), camber)
    f_req = V ** 2 / (127 * R) - e_prov
    return {"e_req": e_req, "e_prov": e_prov, "f_req": f_req, "f_ok": f_req <= f_max,
            "r_min": V ** 2 / (127 * (e_max + f_max)), "runoff": (e_prov + camber) * (width / 2) * rel_grad_n,
            "capped": e_req > e_max}


# ======================================================================================
# 2. FIELD DENSITY AND COMPACTION
# ======================================================================================
SAND_COLS = ["Chainage", "Layer", "Wet soil from hole (g)", "Sand initial (g)", "Sand final (g)",
             "Can (g)", "Can + wet soil (g)", "Can + dry soil (g)"]
CORE_COLS = ["Chainage", "Layer", "Cutter + soil (g)", "Can (g)", "Can + wet soil (g)", "Can + dry soil (g)"]


def density_sample(method: str) -> pd.DataFrame:
    if method == "sand":
        rows = [("0+100", "Subgrade L1", 1502, 6000, 3200, 25, 135, 125), ("0+150", "Subgrade L1", 1475, 6000, 3200, 25, 136, 125),
                ("0+200", "Subgrade L1", 1432, 6000, 3200, 25, 134, 125), ("0+250", "Subgrade L2", 1518, 6000, 3200, 25, 135, 125),
                ("0+300", "Subgrade L2", 1490, 6000, 3200, 25, 137, 126), ("0+350", "Subgrade L2", 1510, 6000, 3200, 25, 135, 125)]
        return pd.DataFrame(rows, columns=SAND_COLS)
    rows = [("0+100", "Subgrade L1", 2975, 25, 135, 125), ("0+150", "Subgrade L1", 2950, 25, 136, 125),
            ("0+200", "Subgrade L1", 2905, 25, 134, 125), ("0+250", "Subgrade L2", 3010, 25, 135, 125)]
    return pd.DataFrame(rows, columns=CORE_COLS)


def density_blank(method: str) -> pd.DataFrame:
    cols = SAND_COLS if method == "sand" else CORE_COLS
    d = pd.DataFrame({c: pd.Series([None] * 3, dtype="object" if c in ("Chainage", "Layer") else "float64") for c in cols})
    return d


def evaluate_density(df: pd.DataFrame, method: str, p: dict) -> pd.DataFrame:
    """Wet density, moisture, dry density and relative compaction per test (IS 2720 Parts 28 / 29)."""
    if method == "sand":
        sand_in_hole = _num(df, "Sand initial (g)") - _num(df, "Sand final (g)") - p["cone"]
        vol = sand_in_hole / p["sand_density"]
        wet = _num(df, "Wet soil from hole (g)") / vol
    else:
        vol = pd.Series(math.pi * p["d"] ** 2 / 4 * p["h"], index=df.index)
        wet = (_num(df, "Cutter + soil (g)") - p["mass_cutter"]) / vol
    can, wc, dc = _num(df, "Can (g)"), _num(df, "Can + wet soil (g)"), _num(df, "Can + dry soil (g)")
    w = (wc - dc) / (dc - can) * 100
    dry = wet / (1 + w / 100)
    rc = dry / p["mdd"] * 100
    clean = lambda s: s.replace([np.inf, -np.inf], np.nan)
    vol, wet, w, dry, rc = map(clean, (vol, wet, w, dry, rc))
    status, remark = [], []
    for r, mw in zip(rc, w):
        if pd.isna(r) or pd.isna(mw):
            status.append("Check inputs"), remark.append("")
            continue
        status.append("Pass" if r >= p["req"] else "Fail - recompact")
        remark.append("Moisture outside OMC tolerance" if p.get("omc", 0) > 0 and abs(mw - p["omc"]) > p["omc_tol"] else "")
    out = df[["Chainage", "Layer"]].copy()
    out["Hole volume (cc)"], out["Wet density (g/cc)"], out["Moisture (%)"] = vol.round(1), wet.round(3), w.round(2)
    out["Dry density (g/cc)"], out["Compaction (%)"] = dry.round(3), rc.round(1)
    out["Status"], out["Remark"] = status, remark
    return out


# ======================================================================================
# 3. PRICE ADJUSTMENT
# ======================================================================================
def price_adjustment(comps: pd.DataFrame, periods: pd.DataFrame, fixed_a: float, vat_pct: float = 0.0, threshold_pct: float = 0.0):
    """Pn = a + sum(b_i * I_i / I_i0).  Adjustment = work done x (Pn - 1), applied only if |Pn - 1| > threshold."""
    f = pd.Series(float(fixed_a), index=periods.index)
    for _, c in comps.iterrows():
        f = f + c["Coefficient"] * _num(periods, c["Component"]) / c["Base index"]
    work = _num(periods, "Work done (NPR)").fillna(0.0)
    change = (f - 1) * 100
    adj = work * (f - 1)
    adj = adj.where(change.abs() > threshold_pct, 0.0).fillna(0.0)
    vat = adj * vat_pct / 100
    out = pd.DataFrame({"Period": periods["Period"], "Work done (NPR)": work, "Price factor Pn": f.round(4),
                        "Change (%)": change.round(2), "Adjustment (NPR)": adj.round(2), "VAT on adjustment (NPR)": vat.round(2)})
    out["Total payable (NPR)"] = (work + adj + vat).round(2)
    out["Check"] = np.where(f.isna(), "Check indices", "")
    out["Cumulative adjustment (NPR)"] = out["Adjustment (NPR)"].cumsum().round(2)
    return out


# ======================================================================================
# 4. BID COMPARISON
# ======================================================================================
def bid_sample() -> pd.DataFrame:
    rows = [(1, "Excavation in ordinary soil", "m3", 5000, 520, 505, 540, 470, 495), (2, "PCC 1:3:6 blinding", "m3", 300, 11800, 11200, 12100, 10500, 11000),
            (3, "RCC M20 in superstructure", "m3", 1200, 17200, 16800, 17900, 15900, 16500), (4, "Reinforcement Fe500D", "kg", 90000, 142, 140, 145, 125, 130),
            (5, "Brick masonry 230 mm", "m3", 800, 14500, 14000, 15100, 14200, 13800), (6, "Cement plaster 12 mm", "m2", 6000, 480, 470, 510, 455, 450),
            (7, "Emulsion paint, two coats", "m2", 8000, 215, 210, 220, 205, 200), (8, "Vitrified tile flooring", "m2", 1500, 3100, 3050, 3200, 2950, None)]
    return pd.DataFrame(rows, columns=["Item No.", "Description", "Unit", "Quantity", "Engineer's Estimate",
                                       "Bidder A", "Bidder B", "Bidder C", "Bidder D"])


def compare_bids(df, bidders, qty_col="Quantity", est_col=None, vat_pct=13.0, low_pct=85.0, dev_pct=20.0):
    q = _num(df, qty_col).fillna(0.0)
    est = _num(df, est_col) if est_col else None
    est_total = float((q * est.fillna(0)).sum()) if est is not None else None
    rows = []
    for b in bidders:
        r = _num(df, b)
        total = float((q * r.fillna(0)).sum())
        rows.append({"Bidder": b, "Items quoted": int((r.notna() & (q > 0)).sum()), "Items missing": int((r.isna() & (q > 0)).sum()),
                     "Total excl. VAT (NPR)": round(total, 2)})
    t = pd.DataFrame(rows)
    t["VAT (NPR)"] = (t["Total excl. VAT (NPR)"] * vat_pct / 100).round(2)
    t["Total incl. VAT (NPR)"] = (t["Total excl. VAT (NPR)"] + t["VAT (NPR)"]).round(2)
    ok = t["Items missing"] == 0
    t["Rank"] = "Incomplete"
    t.loc[ok, "Rank"] = "L" + t.loc[ok, "Total excl. VAT (NPR)"].rank(method="min").astype(int).astype(str)
    low = t.loc[ok, "Total excl. VAT (NPR)"].min() if ok.any() else np.nan
    avg = t.loc[ok, "Total excl. VAT (NPR)"].mean() if ok.any() else np.nan
    t["% above lowest"] = np.where(ok & (low > 0), (t["Total excl. VAT (NPR)"] / low - 1) * 100, np.nan).round(2)
    t["% vs average"] = np.where(ok & (avg > 0), (t["Total excl. VAT (NPR)"] / avg - 1) * 100, np.nan).round(2)
    flags = []
    if est_total:
        t["% vs estimate"] = ((t["Total excl. VAT (NPR)"] / est_total - 1) * 100).round(2)
    for _, r in t.iterrows():
        f = []
        if r["Items missing"]:
            f.append("Missing rates")
        if est_total and r["Total excl. VAT (NPR)"] < low_pct / 100 * est_total:
            f.append(f"Below {low_pct:g}% of estimate - clarify")
        flags.append("; ".join(f))
    t["Flags"] = flags
    rates = pd.concat({b: _num(df, b) for b in bidders}, axis=1)
    items = df[[c for c in ["Item No.", "Description", "Unit", qty_col, est_col] if c and c in df.columns]].copy()
    items["Lowest rate"] = rates.min(axis=1)
    items["Lowest bidder"] = rates.idxmin(axis=1).where(rates.notna().any(axis=1))
    items["Highest rate"] = rates.max(axis=1)
    items["Average rate"] = rates.mean(axis=1).round(2)
    items["Spread (%)"] = ((items["Highest rate"] / items["Lowest rate"] - 1) * 100).round(1)
    unbalanced = None
    if est is not None:
        dev = rates.div(est.where(est > 0), axis=0) - 1
        unbalanced = pd.DataFrame({"Bidder": bidders, f"Items above estimate by > {dev_pct:g}%": [int((dev[b] > dev_pct / 100).sum()) for b in bidders],
                                   f"Items below estimate by > {dev_pct:g}%": [int((dev[b] < -dev_pct / 100).sum()) for b in bidders]})
    return t, items, unbalanced, est_total


# ======================================================================================
# 5. MATERIAL APPROVAL REGISTER
# ======================================================================================
REG_STATUS = ["Submitted", "Under review", "Approved", "Approved as noted", "Rejected", "Resubmit"]
REG_COLS = ["Ref no.", "Material / item", "Manufacturer / supplier", "Spec clause", "Submitted", "Status", "Response date", "Remarks"]


def register_sample() -> pd.DataFrame:
    rows = [("MAR-001", "OPC 43 grade cement", "Supplier A", "Cl. 1.2", "2026-11-01", "Approved", "2026-11-06", ""),
            ("MAR-002", "Fe500D reinforcement bars", "Supplier B", "Cl. 4.1", "2026-11-10", "Approved as noted", "2026-11-18", "Mill test certificate required per lot"),
            ("MAR-003", "Coarse aggregate 20 mm", "Quarry C", "Cl. 2.3", "2026-11-20", "Under review", None, ""),
            ("MAR-004", "Bitumen VG-30", "Supplier D", "Cl. 5.6", "2026-12-01", "Submitted", None, ""),
            ("MAR-005", "Waterstop PVC 230 mm", "Supplier E", "Cl. 6.2", "2026-11-15", "Rejected", "2026-11-22", "Does not meet the specified thickness")]
    d = pd.DataFrame(rows, columns=REG_COLS)
    for c in ("Submitted", "Response date"):
        d[c] = pd.to_datetime(d[c]).dt.date
    return d


def register_metrics(df: pd.DataFrame, today, review_days: int) -> pd.DataFrame:
    d = df.copy()
    sub, resp = pd.to_datetime(d["Submitted"], errors="coerce"), pd.to_datetime(d["Response date"], errors="coerce")
    pending = d["Status"].isin(["Submitted", "Under review"])
    end = resp.where(resp.notna(), pd.Timestamp(today))
    d["Days taken / open"] = (end - sub).dt.days
    d["Overdue"] = np.where(pending & sub.notna() & (d["Days taken / open"] > review_days), "OVERDUE", "")
    return d


# ======================================================================================
# 6. CEMENT AND STEEL RECONCILIATION
# ======================================================================================
# Legacy sample data (no longer used by the page, safe to delete)
CEMENT_WORKS = [("PCC M10 (1:3:6)", 40.0, 220.0), ("RCC M20", 120.0, 400.0), ("RCC M25", 60.0, 440.0)]
STEEL_SAMPLE = [(10, 4200.0, 300.0, 1200.0, 250.0), (12, 6500.0, 500.0, 3600.0, 300.0), (16, 8200.0, 800.0, 8200.0, 600.0)]


def steel_unit_weight(d_mm):
    return d_mm ** 2 / 162.2  # kg per metre


def _recon_status(actual, theo, allowed, under_pct):
    if pd.isna(actual) or pd.isna(theo) or theo <= 0:
        return "Check inputs"
    if actual > allowed:
        return "Excess consumption"
    if actual < theo * (1 - under_pct / 100):
        return "Under-consumption - check quantities"
    return "Within allowance"


def cement_recon(works: pd.DataFrame, wastage_pct, bag_kg, opening, received, returned, closing, under_pct=5.0):
    theo = float((_num(works, "Quantity (m3)").fillna(0) * _num(works, "Cement (kg/m3)").fillna(0)).sum())
    allowed = theo * (1 + wastage_pct / 100)
    actual = (opening + received - returned - closing) * bag_kg
    return {"theoretical": theo, "allowed": allowed, "actual": actual, "variance": actual - allowed,
            "variance_pct": (actual / theo - 1) * 100 if theo else float("nan"), "status": _recon_status(actual, theo, allowed, under_pct)}


# ---- cement: mix library, so cement per m3 is filled in automatically ---------------------------
CEMENT_DENSITY = 1440  # kg per m3 of loose cement
MIX_COLS = ["Mix / Grade", "Basis", "Cement (kg/m3)"]
WORK_COLS = ["Work item", "Mix / Grade", "Quantity (m3)", "Cement (kg/m3)"]
_DESIGN = "Design mix (indicative)"


def nominal_cement(parts, dry_factor) -> float:
    """Cement kg per m3 by the dry-volume method. parts=(1, 1.5, 3) with dry_factor 1.54 is M20 concrete; mortar uses 1.27."""
    return float(round(dry_factor / sum(parts) * CEMENT_DENSITY))


def mix_library_default() -> pd.DataFrame:
    rows = [("M5", "Nominal 1:5:10", nominal_cement((1, 5, 10), 1.54)), ("M7.5", "Nominal 1:4:8", nominal_cement((1, 4, 8), 1.54)),
            ("M10", "Nominal 1:3:6", nominal_cement((1, 3, 6), 1.54)), ("M15", "Nominal 1:2:4", nominal_cement((1, 2, 4), 1.54)),
            ("M20", "Nominal 1:1.5:3", nominal_cement((1, 1.5, 3), 1.54)),
            ("M25", _DESIGN, 380.0), ("M30", _DESIGN, 400.0), ("M35", _DESIGN, 420.0),
            ("CM 1:3", "Mortar 1:3", nominal_cement((1, 3), 1.27)), ("CM 1:4", "Mortar 1:4", nominal_cement((1, 4), 1.27)),
            ("CM 1:5", "Mortar 1:5", nominal_cement((1, 5), 1.27)), ("CM 1:6", "Mortar 1:6", nominal_cement((1, 6), 1.27))]
    return pd.DataFrame(rows, columns=MIX_COLS)


def cement_sample() -> pd.DataFrame:
    nan = float("nan")
    rows = [("PCC levelling course", "M10", 20.0, nan), ("Footings", "M20", 30.0, nan), ("Columns", "M25", 12.0, nan),
            ("Beams and slabs", "M25", 40.0, nan), ("Brick masonry (mortar)", "CM 1:6", 25.0, nan), ("Plaster (mortar)", "CM 1:4", 20.0, nan)]
    return pd.DataFrame(rows, columns=WORK_COLS)


def cement_lines(works: pd.DataFrame, lib: pd.DataFrame, bag_kg: float) -> pd.DataFrame:
    """Cement kg/m3 comes from the mix library unless the user typed an override. Adds total kg and bags per work item."""
    w = works.dropna(how="all").copy()
    w["Work item"] = w["Work item"].fillna("").astype(str) if "Work item" in w.columns else ""
    w["Mix / Grade"] = w["Mix / Grade"] if "Mix / Grade" in w.columns else np.nan
    w["Quantity (m3)"] = _num(w, "Quantity (m3)").fillna(0.0)
    manual = _num(w, "Cement (kg/m3)")
    lookup = dict(zip(lib["Mix / Grade"].astype(str), _num(lib, "Cement (kg/m3)")))
    auto = w["Mix / Grade"].map(lookup)
    use_manual = manual.notna() & (manual > 0)
    w["Cement (kg/m3)"] = manual.where(use_manual, auto).fillna(0.0)
    w["Basis"] = np.where(use_manual, "Manual override", np.where(auto.notna(), "Mix library", "Not set"))
    w["Cement (kg)"] = w["Quantity (m3)"] * w["Cement (kg/m3)"]
    w["Cement (bags)"] = w["Cement (kg)"] / bag_kg
    return w[["Work item", "Mix / Grade", "Quantity (m3)", "Cement (kg/m3)", "Basis", "Cement (kg)", "Cement (bags)"]].reset_index(drop=True)


# ---- steel: member-wise BBS, stock register and reconciliation ----------------------------------
DIA_OPTIONS = ["6", "8", "10", "12", "14", "16", "18", "20", "22", "25", "28", "32", "36", "40"]
BBS_COLS = ["Member / Description", "Dia (mm)", "Members (nos)", "Bars / member", "Cut length (m)"]
STOCK_COLS = ["Dia (mm)", "Opening (kg)", "Received (kg)", "Returned (kg)", "Closing (kg)"]


def bbs_sample() -> pd.DataFrame:
    rows = [("Footings, main mesh", "12", 10.0, 16.0, 2.20), ("Columns, main bars", "16", 12.0, 8.0, 3.60),
            ("Columns, stirrups", "8", 12.0, 24.0, 1.10), ("Beams, main bars", "20", 12.0, 4.0, 5.80),
            ("Beams, stirrups", "8", 12.0, 30.0, 1.30), ("Slab, main bars", "10", 1.0, 60.0, 4.50),
            ("Slab, distribution bars", "8", 1.0, 50.0, 4.00)]
    return pd.DataFrame(rows, columns=BBS_COLS)


def quick_bbs_sample() -> pd.DataFrame:
    return pd.DataFrame([("8", 985.0), ("10", 270.0), ("12", 352.0), ("16", 345.6), ("20", 278.4)], columns=["Dia (mm)", "BBS length (m)"])


def stock_sample() -> pd.DataFrame:
    rows = [("8", 50.0, 400.0, 0.0, 54.0), ("10", 20.0, 180.0, 0.0, 30.0), ("12", 0.0, 350.0, 0.0, 31.0),
            ("16", 100.0, 600.0, 0.0, 144.0), ("20", 0.0, 750.0, 0.0, 50.0)]
    return pd.DataFrame(rows, columns=STOCK_COLS)


def bbs_member_calc(df: pd.DataFrame) -> pd.DataFrame:
    """Total length = members x bars per member x cut length. Weight uses d^2/162.2."""
    d = df.dropna(how="all").copy()
    d["Member / Description"] = d["Member / Description"].fillna("").astype(str) if "Member / Description" in d.columns else ""
    d["Dia (mm)"] = _num(d, "Dia (mm)")
    for c in ["Members (nos)", "Bars / member", "Cut length (m)"]:
        d[c] = _num(d, c).fillna(0.0)
    d = d[d["Dia (mm)"].notna()].copy()
    d["Total length (m)"] = d["Members (nos)"] * d["Bars / member"] * d["Cut length (m)"]
    d["Unit weight (kg/m)"] = d["Dia (mm)"].map(steel_unit_weight)
    d["Weight (kg)"] = d["Total length (m)"] * d["Unit weight (kg/m)"]
    return d[BBS_COLS + ["Total length (m)", "Unit weight (kg/m)", "Weight (kg)"]].reset_index(drop=True)


def bbs_by_dia(df: pd.DataFrame, col: str = "Total length (m)") -> pd.DataFrame:
    """Add up the BBS length of every row with the same diameter."""
    if df.empty:
        return pd.DataFrame({"Dia (mm)": pd.Series(dtype=float), "BBS length (m)": pd.Series(dtype=float)})
    return df.groupby("Dia (mm)", as_index=False)[col].sum().rename(columns={col: "BBS length (m)"})


def steel_combine(bbs: pd.DataFrame, stock: pd.DataFrame) -> pd.DataFrame:
    """One row per diameter: BBS length from the work done plus stock from the register (rows of the same diameter are added)."""
    s = stock.copy()
    s["Dia (mm)"] = _num(s, "Dia (mm)")
    s = s[s["Dia (mm)"].notna()].copy()
    for c in STOCK_COLS[1:]:
        s[c] = _num(s, c).fillna(0.0)
    s = s.groupby("Dia (mm)", as_index=False)[STOCK_COLS[1:]].sum()
    return bbs.merge(s, on="Dia (mm)", how="outer").fillna(0.0).sort_values("Dia (mm)").reset_index(drop=True)


def _steel_status(actual, theo, allowed, under_pct, stock_total):
    if pd.isna(actual):
        return "Check inputs"
    if actual < 0:
        return "Check stock entries"
    if theo > 0 and stock_total == 0:
        return "No stock entered"
    if pd.isna(theo) or theo <= 0:
        return "No BBS length" if actual > 0 else "Check inputs"
    return _recon_status(actual, theo, allowed, under_pct)


def steel_recon(df: pd.DataFrame, wastage_pct, under_pct=5.0, bar_len=12.0):
    """df columns: Dia (mm), BBS length (m), Opening (kg), Received (kg), Closing (kg) and optionally Returned (kg)."""
    dia = _num(df, "Dia (mm)")
    bbs = _num(df, "BBS length (m)")
    opening, received, closing = _num(df, "Opening (kg)"), _num(df, "Received (kg)"), _num(df, "Closing (kg)")
    returned = _num(df, "Returned (kg)").fillna(0.0)
    d = pd.DataFrame({"Dia (mm)": dia})
    d["Unit weight (kg/m)"] = dia.map(steel_unit_weight).round(3)
    d["BBS length (m)"] = bbs.round(2)
    d["Theoretical (kg)"] = (bbs * d["Unit weight (kg/m)"]).round(1)
    d["Allowed incl. wastage (kg)"] = (d["Theoretical (kg)"] * (1 + wastage_pct / 100)).round(1)
    d["Opening (kg)"], d["Received (kg)"], d["Returned (kg)"], d["Closing (kg)"] = opening, received, returned, closing
    d["Actual used (kg)"] = (opening + received - returned - closing).round(1)
    d["Variance vs allowed (kg)"] = (d["Actual used (kg)"] - d["Allowed incl. wastage (kg)"]).round(1)
    d["Variance vs theoretical (%)"] = ((d["Actual used (kg)"] / d["Theoretical (kg)"] - 1) * 100).replace([np.inf, -np.inf], np.nan).round(2)
    d["Bars used (nos)"] = (d["Actual used (kg)"] / (d["Unit weight (kg/m)"] * bar_len)).replace([np.inf, -np.inf], np.nan).round(1)
    stock_total = opening.fillna(0) + received.fillna(0) + returned + closing.fillna(0)
    d["Status"] = [_steel_status(a, t, al, under_pct, st) for a, t, al, st in
                   zip(d["Actual used (kg)"], d["Theoretical (kg)"], d["Allowed incl. wastage (kg)"], stock_total)]
    return d