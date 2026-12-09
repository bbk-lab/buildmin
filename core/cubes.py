"""Concrete cube test calculations and submission-report sections."""
import html
import pandas as pd
from core.calcs import ASSUMED_SD

AGES = (7, 14, 28)


def limits(fck, sd=None):
    """IS 456 Table 11 limits: (required group mean, required individual, SD used)."""
    sd = round((sd or ASSUMED_SD.get(fck, 5.0)) * 2) / 2
    m = 3 if fck <= 15 else 4
    return max(fck + 0.825 * sd, fck + m), fck - m, sd


def cube_table(df):
    t = df.dropna(subset=["Cast date", "Age (days)", "Load (kN)", "Size (mm)"]).copy()
    t["Cast date"] = pd.to_datetime(t["Cast date"])
    t["Test date"] = (t["Cast date"] + pd.to_timedelta(t["Age (days)"], unit="D")).dt.strftime("%d-%b-%Y")
    t["Cast date"] = t["Cast date"].dt.strftime("%d-%b-%Y")
    t["Age (days)"] = t["Age (days)"].astype(int)
    t["Area (mm2)"] = (t["Size (mm)"] ** 2).astype(int)
    t["Density (kg/m3)"] = (t["Weight (kg)"] / (t["Size (mm)"] / 1000) ** 3).round(0)
    t["Strength (N/mm2)"] = (t["Load (kN)"] * 1000 / t["Area (mm2)"]).round(2)
    return t[["Sample", "Member", "Cast date", "Test date", "Age (days)", "Cube", "Weight (kg)",
              "Density (kg/m3)", "Size (mm)", "Load (kN)", "Strength (N/mm2)"]]


def sample_summary(t):
    s = t.groupby(["Sample", "Age (days)"])["Strength (N/mm2)"].agg(["mean", "count", "max", "min"]).reset_index()
    s["Result (N/mm2)"] = s["mean"].round(2)
    s["Max deviation %"] = (s[["max", "min"]].sub(s["mean"], axis=0).abs().max(axis=1) / s["mean"] * 100).round(1)
    s["Check (within 15%)"] = s["Max deviation %"].map(lambda x: "OK" if x <= 15 else "Retest")
    return s.rename(columns={"count": "Cubes"})[["Sample", "Age (days)", "Cubes", "Result (N/mm2)", "Max deviation %", "Check (within 15%)"]]


def early_check(summ, fck, reqs):
    rows = []
    for age, pct in reqs.items():
        need = round(fck * pct / 100, 2)
        for _, r in summ[summ["Age (days)"] == age].iterrows():
            rows.append({"Sample": r["Sample"], "Age (days)": age, "Result (N/mm2)": r["Result (N/mm2)"],
                         "Required % of fck": pct, "Required (N/mm2)": need,
                         "Status": "Pass" if r["Result (N/mm2)"] >= need else "Fail"})
    return pd.DataFrame(rows, columns=["Sample", "Age (days)", "Result (N/mm2)", "Required % of fck", "Required (N/mm2)", "Status"])


def _b(kind, text):
    return f'<span class="bm-b {kind}">{text}</span>'


def boxes_html(summ, fck, reqs, acc, sd):
    out = []
    for age in AGES:
        r = summ[summ["Age (days)"] == age]["Result (N/mm2)"]
        if r.empty:
            val, sub, crit, b = "-", "No results entered", "", _b("", "No data")
        else:
            val, sub = f"{r.mean():.2f}", f"N/mm2 average of {len(r)} sample(s), {100 * r.mean() / fck:.0f}% of fck"
            if age == 28:
                rm, ri, _s = limits(fck, sd)
                crit = f"IS 456 Table 11: mean of each group of 4 samples at least {rm:.2f} and every result at least {ri:.2f} N/mm2"
                b = _b("", "Needs 4 samples") if acc.empty else (_b("ok", "Accepted") if (acc["Status"] == "Pass").all() else _b("bad", "Not accepted"))
            else:
                need = fck * reqs[age] / 100
                crit = f"Project criterion: each sample at least {need:.2f} N/mm2 ({reqs[age]:g}% of fck)"
                b = _b("ok", "Satisfactory") if (r >= need).all() else _b("bad", "Below criterion")
        out.append(f'<div class="bm-box"><h4>{age}-day test</h4><div class="bm-big">{val}</div>'
                   f'<div class="bm-sub">{sub}</div><div class="bm-crit">{crit}</div>{b}</div>')
    return '<div class="bm-grid">' + "".join(out) + "</div>"


def conclusion(early, acc, retest):
    pts = []
    for age in (7, 14):
        e = early[early["Age (days)"] == age]
        if len(e):
            pts.append(f"{age}-day results: " + ("all samples meet the early-age criterion for this project." if (e["Status"] == "Pass").all()
                       else "one or more samples are below the early-age criterion for this project."))
    pts.append("28-day results: " + (("all groups satisfy the IS 456 Table 11 acceptance criteria." if (acc["Status"] == "Pass").all()
               else "one or more groups do not satisfy IS 456 Table 11. Refer the result to the Engineer for further action, for example core tests.") if len(acc)
               else "IS 456 Table 11 acceptance needs at least 4 samples tested at 28 days."))
    if retest:
        pts.append("Some samples have a cube more than 15% from the sample average and should be reviewed or retested.")
    return pts


def tbl(df):
    h = df.to_html(index=False, border=0, classes="bm-t")
    return (h.replace(">Pass<", '><b class="ok">Pass</b><').replace(">Fail<", '><b class="bad">Fail</b><')
             .replace(">Retest<", '><b class="bad">Retest</b><'))


def report_body(info, t, summ, early, acc, boxes, concl, names):
    cells = "".join(f"<div><span>{html.escape(k)}</span>{html.escape(str(v)) or '-'}</div>" for k, v in info.items())
    early_html = tbl(early) if len(early) else "<p>No 7-day or 14-day results entered.</p>"
    acc_html = tbl(acc) if len(acc) else "<p>IS 456 group acceptance needs at least 4 samples tested at 28 days.</p>"
    points = "".join(f"<li>{html.escape(p)}</li>" for p in concl)
    notes = ("<ul style='font-size:12px'><li>Cube strength = failure load / loaded area. A sample result is the average of its cubes; "
             "a cube more than 15% from that average calls for review or retest.</li>"
             "<li>IS 456 sets acceptance criteria for 28-day strength only. The 7-day and 14-day checks monitor early strength "
             "against the percentages of fck stated for this project.</li>"
             "<li>Standard deviation is the established value if supplied, otherwise the assumed value for the grade, rounded to 0.5 N/mm2.</li></ul>")
    sign = "".join(f"<div><b>{html.escape(n) or '&nbsp;'}</b><br>{role}<br>Date: ____________</div>"
                   for n, role in zip(names, ("Prepared by", "Checked by", "Approved by")))
    return (f"<h2>Report details</h2><div class='bm-info'>{cells}</div><h2>Results and acceptance by age</h2>{boxes}"
            f"<h2>Conclusion</h2><ul style='font-size:13px'>{points}</ul>"
            f"<h2>Calculation table</h2>{tbl(t)}<h2>Sample results</h2>{tbl(summ)}"
            f"<h2>Early-age checks (7 and 14 days)</h2>{early_html}"
            f"<h2>28-day acceptance, IS 456 Table 11</h2>{acc_html}<h2>Basis of assessment</h2>{notes}"
            f"<div class='bm-sign'>{sign}</div>")
