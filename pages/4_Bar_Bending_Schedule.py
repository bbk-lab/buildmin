from core.auth import require_login
from core.store import save_load
require_login()
from core.ui import shell
shell(__file__)
import os, re
from datetime import date
from io import BytesIO
import pandas as pd
import streamlit as st
from core.bbs import (COLS, SHAPES, LEGEND, CFG, compute, read_bbs, analyse_shapes, order_rows, draft_from_members,
                      ai_read_drawing, report_body)
from core.brand import APP_CSS, shell, show_html, print_button
from core.calcs import cutting_plan

st.markdown(APP_CSS, unsafe_allow_html=True)
st.title("Bar bending schedule")
top = st.container()          # Print and download buttons are filled in here
ss = st.session_state
ss.setdefault("ver", 0)
ss.setdefault("bbs", pd.DataFrame([
    ["1", "B1 bottom", "Straight", 16, 6, 4300, 0, 0], ["2", "B1 stirrups", "Stirrup", 8, 30, 180, 330, 0],
    ["3", "C1 vertical", "L-bar", 16, 8, 3000, 400, 0], ["4", "Sunshade", "U-bar", 10, 20, 900, 150, 150],
    ["5", "Bent-up bar", "Crank bar", 16, 4, 4300, 300, 0], ["6", "Round column ring", "Circular ring", 8, 25, 400, 300, 0],
], columns=COLS))

with st.expander("Settings: bend and hook values, your own shape rules, report details"):
    st.markdown("**Bend and hook values** (check against your detailing code)")
    a, b, c, d_ = st.columns(4)
    cfg = {"bend90": a.number_input("90 degree bend, x dia", 0.0, 5.0, CFG["bend90"]),
           "bend135": b.number_input("135 degree bend, x dia", 0.0, 5.0, CFG["bend135"]),
           "hook_ext": c.number_input("Hook extension, x dia", 0.0, 20.0, CFG["hook_ext"]),
           "hook_min": d_.number_input("Hook extension minimum (mm)", 0.0, 200.0, CFG["hook_min"]),
           "crank": CFG["crank"]}
    st.markdown("**Your shape rules.** If a bar description contains the keyword, it gets that shape. Add your own words.")
    rule_df = st.data_editor(pd.DataFrame({"Keyword": ["stem", "landing", "support", "wall vertical", "sunshade"],
                                           "Shape": ["L-bar", "L-bar", "U-bar", "U-bar", "L-bar"]}),
                             num_rows="dynamic", key="rules",
                             column_config={"Shape": st.column_config.SelectboxColumn(options=SHAPES[:-1])})
    rules = [(r.Shape, re.escape(str(r.Keyword).strip())) for r in rule_df.itertuples() if str(r.Keyword).strip() not in ("", "nan", "None") and r.Shape]
    st.markdown("**Report details**")
    a, b, c = st.columns(3)
    info = {"Project": a.text_input("Project", ""), "Structure": b.text_input("Structure", ""),
            "Drawing ref.": c.text_input("Drawing ref.", ""), "Report date": date.today().strftime("%d %b %Y")}
    x, y, z = st.columns(3)
    names = [x.text_input("Prepared by", ""), y.text_input("Checked by", ""), z.text_input("Approved by", "")]
    with st.popover("How to enter A, B and C"):
        for k, v in LEGEND.items():
            st.write(f"**{k}:** {v}")

with st.container(border=True):
    st.subheader("1. Load your schedule")
    src = st.radio("Source", ["Type manually", "Upload an existing BBS", "Read a plan drawing (AI)"], horizontal=True)
    if src == "Upload an existing BBS":
        f = st.file_uploader("BBS file (PDF, Excel or CSV)", type=["pdf", "xlsx", "xls", "csv"])
        if f and st.button("Load and analyse shapes"):
            try:
                ss.bbs, ss.ver = analyse_shapes(read_bbs(f), cfg, rules), ss.ver + 1
            except Exception as e:
                st.error(str(e))
    elif src == "Read a plan drawing (AI)":
        f = st.file_uploader("Plan drawing (PDF, PNG or JPG)", type=["pdf", "png", "jpg", "jpeg"], key="plan")
        key = st.text_input("Anthropic API key", os.environ.get("ANTHROPIC_API_KEY", ""), type="password")
        cover = st.number_input("Clear cover (mm)", 10, 75, 25)
        if f and key and st.button("Read drawing and draft BBS"):
            with st.spinner("Reading the drawing..."):
                try:
                    ss.bbs, ss.ver = draft_from_members(ai_read_drawing(f.getvalue(), f.type, key), cover), ss.ver + 1
                except Exception as e:
                    st.error(f"Could not read the drawing: {e}")
        st.caption("This is a draft from member sizes and simple detailing rules. Check every row against the structural drawings.")

st.subheader("2. Edit the schedule")
ed = st.data_editor(ss.bbs, num_rows="dynamic", key=f"bbs_ed_{ss.ver}",
                    disabled=[c for c in ["Basis"] if c in ss.bbs.columns],
                    column_config={"Shape": st.column_config.SelectboxColumn(options=SHAPES, required=True)})
ed["Shape"] = ed["Shape"].fillna("Straight")
save_load("bbs", "bbs", ed, ver_key="ver")
if st.button("Analyse shapes of 'Given length' rows again"):
    ss.bbs, ss.ver = analyse_shapes(ed, cfg, rules), ss.ver + 1
    st.rerun()
unknown = ed[ed["Shape"] == "Given length"]
if len(unknown):
    st.warning(f"{len(unknown)} row(s) have no shape yet: " + ", ".join(unknown["Member"].astype(str).head(8))
               + ". Choose a Shape in the table, or add a keyword rule in Settings and analyse again.")
order = st.radio("Order rows by", ["As entered", "Diameter", "Shape", "Member"], horizontal=True)
d = order_rows(compute(ed, cfg), order)
if d.empty:
    st.warning("Enter at least one bar with a diameter."); st.stop()

body = report_body(d, info, names)
page, printable = shell("Bar Bending Schedule", body), shell("Bar Bending Schedule", body, autoprint=True)
xl = BytesIO()
d.to_excel(xl, sheet_name="BBS", index=False)

def buttons(where, tag):
    with where:
        p, q, r = st.columns(3)
        with p:
            print_button(printable)
        q.download_button("Download BBS (HTML)", page, "bbs.html", mime="text/html", key="h" + tag)
        r.download_button("Download BBS (Excel)", xl.getvalue(), "bbs.xlsx", key="x" + tag)

buttons(top, "top")
a, b = st.columns(2)
a.metric("Total steel (kg)", f"{d['Weight (kg)'].sum():,.1f}")
b.metric("Total steel (tonnes)", f"{d['Weight (kg)'].sum() / 1000:,.3f}")
if "Basis" in d and d["Basis"].astype(str).str.contains("estimated").any():
    st.info("Shapes were detected from the bar descriptions. A, B and C are estimates that reproduce your cut lengths. "
            "Check them against the drawings.")

st.subheader("3. Printable schedule with figures")
buttons(st.container(), "mid")
show_html(page, min(1000, 420 + 85 * len(d)))     # the full report, with its own Print button inside

st.subheader("4. Cutting optimiser")
stock = st.number_input("Stock bar length (m)", 1.0, 20.0, 12.0)
for dia, g in d.groupby("Dia (mm)"):
    pieces = [(m, l) for m, l, n in zip(g["Mark"], g["Cut length (m)"], g["Nos"]) for _ in range(int(n))]
    bins, over = cutting_plan(pieces, stock)
    waste = 100 * (1 - sum(x["used"] for x in bins) / (len(bins) * stock)) if bins else 0
    st.write(f"**{dia:g} mm:** {len(bins)} stock bars, waste {waste:.1f}%" + (f", {len(over)} piece(s) longer than stock need laps" if over else ""))
