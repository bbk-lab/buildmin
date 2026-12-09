"""BuildMinAI core calculations. Pure Python, no UI, reusable for web and desktop."""
import math

ASSUMED_SD = {10: 3.5, 15: 3.5, 20: 4.0, 25: 4.0, 30: 5.0, 35: 5.0, 40: 5.0, 45: 5.0, 50: 5.0}


def bar_kg_per_m(dia_mm):
    return dia_mm * dia_mm / 162.0


def fmt_ch(m):
    km = int(m // 1000)
    return f"{km}+{m - km * 1000:06.2f}"


def curve_elements(radius, delta_deg, pi_ch):
    if not (0 < delta_deg < 180) or radius <= 0:
        raise ValueError("Radius must be > 0 and deflection angle between 0 and 180 degrees.")
    h = math.radians(delta_deg) / 2
    t = radius * math.tan(h)
    length = 2 * radius * h
    return {"Tangent T": t, "Length L": length, "External E": radius * (1 / math.cos(h) - 1),
            "Mid-ordinate M": radius * (1 - math.cos(h)), "Long chord": 2 * radius * math.sin(h),
            "PC": pi_ch - t, "PT": pi_ch - t + length}


def cube_acceptance(fck, results, sd=None):
    """Group-of-4 acceptance after IS 456 Table 11. Confirm against your contract's code."""
    sd = round((sd or ASSUMED_SD.get(fck, 5.0)) * 2) / 2
    margin = 3 if fck <= 15 else 4
    req_mean = max(fck + 0.825 * sd, fck + margin)
    req_ind = fck - margin
    rows = []
    for i in range(0, len(results) - len(results) % 4, 4):
        g = results[i:i + 4]
        mean, low = sum(g) / 4, min(g)
        rows.append({"Group": i // 4 + 1, "Results": ", ".join(f"{x:g}" for x in g), "Mean": round(mean, 2),
                     "Required mean": round(req_mean, 2), "Lowest": low, "Required individual": req_ind,
                     "Status": "Pass" if mean >= req_mean and low >= req_ind else "Fail"})
    return rows, len(results) % 4


def cutting_plan(pieces, stock=12.0):
    """First-fit decreasing. pieces: list of (mark, length_m). Returns bins, oversize."""
    bins, over = [], []
    for mark, ln in sorted(pieces, key=lambda p: -p[1]):
        if ln > stock:
            over.append((mark, ln)); continue
        for b in bins:
            if stock - b["used"] >= ln - 1e-9:
                b["cuts"].append(mark); b["used"] += ln; break
        else:
            bins.append({"cuts": [mark], "used": ln})
    return bins, over


def avg_end_area(stations):
    """stations: list of (chainage, cut_area, fill_area). Returns segment rows with volumes."""
    s = sorted(stations)
    out, cc, cf = [], 0.0, 0.0
    for (c1, a1, f1), (c2, a2, f2) in zip(s, s[1:]):
        d = c2 - c1
        cut, fill = (a1 + a2) / 2 * d, (f1 + f2) / 2 * d
        cc += cut; cf += fill
        out.append({"From": fmt_ch(c1), "To": fmt_ch(c2), "Length (m)": d, "Cut (m3)": round(cut, 2),
                    "Fill (m3)": round(fill, 2), "Cumulative cut": round(cc, 2), "Cumulative fill": round(cf, 2)})
    return out


def rate_build(direct, overhead_pct, profit_pct, vat_pct):
    oh = direct * overhead_pct / 100
    sub = direct + oh
    pr = sub * profit_pct / 100
    net = sub + pr
    vat = net * vat_pct / 100
    return {"Direct cost": direct, "Overhead": oh, "Profit": pr, "Rate before VAT": net, "VAT": vat, "Rate incl. VAT": net + vat}


def rational_q(c, i_mm_hr, area_ha):
    """Rational method peak flow in m3/s. Q = 0.278 C i A with A in km2."""
    return 0.278 * c * i_mm_hr * (area_ha / 100.0)


def manning_pipe_full(dia_m, n, slope):
    """Full-flow circular pipe by Manning. Returns (Q m3/s, V m/s)."""
    area, r = math.pi * dia_m ** 2 / 4, dia_m / 4
    v = (1 / n) * r ** (2 / 3) * slope ** 0.5
    return area * v, v
