from core.auth import require_login
from core.store import save_load
require_login()
from core.ui import shell
shell(__file__)
import base64, json
from datetime import date, timedelta
from io import BytesIO
import pandas as pd
import streamlit as st
from core.brand import APP_CSS, shell, show_html
from core.calcs import cube_acceptance
from core.cubes import cube_table, sample_summary, early_check, boxes_html, conclusion, report_body, tbl

st.markdown(APP_CSS, unsafe_allow_html=True)
st.title("Concrete cube test report")
top = st.container()

with st.container(border=True):
    st.subheader("Submission details")
    a, b, c = st.columns(3)
    project = a.text_input("Project", "Sample Hill Road")
    contract = b.text_input("Contract no.", "")
    ref = c.text_input("Report reference no.", "CUBE-001")
    a, b, c = st.columns(3)
    contractor = a.text_input("Contractor", "")
    to = b.text_input("Submitted to (Engineer / authority)", "")
    structure = c.text_input("Structure / location", "Slab, Level 2")
    a, b, c = st.columns(3)
    lab = a.text_input("Testing laboratory", "")
    machine = b.text_input("Testing machine ID and calibration date", "")
    cement = c.text_input("Cement type and mix design ref.", "OPC, Mix M25-01")
    a, b, c = st.columns(3)
    curing = a.text_input("Curing method", "Water curing at 27 +/- 2 C")
    logo_file = b.file_uploader("Your company logo (optional)", type=["png", "jpg", "jpeg"])
    c.caption("Test method: IS 516. Acceptance: IS 456.")
with st.container(border=True):
    st.subheader("Acceptance criteria")
    a, b, c, d = st.columns(4)
    grade = a.selectbox("Grade", [15, 20, 25, 30, 35, 40], index=2, format_func=lambda g: f"M{g}")
    sd = b.number_input("Established std deviation, N/mm2 (0 = assumed)", 0.0, 10.0, 0.0, 0.5)
    r7 = c.number_input("7-day minimum, % of fck", 0.0, 100.0, 65.0, 1.0)
    r14 = d.number_input("14-day minimum, % of fck", 0.0, 100.0, 90.0, 1.0)
    st.caption("IS 456 gives acceptance rules for 28 days only. Set the 7-day and 14-day percentages from your project specification.")

cast = date.today() - timedelta(days=30)
def mk(s, age, loads):
    return [{"Sample": s, "Member": structure, "Cast date": cast, "Age (days)": age, "Cube": i + 1,
             "Weight (kg)": round(8.40 + 0.05 * i, 2), "Load (kN)": l, "Size (mm)": 150} for i, l in enumerate(loads)]
start = pd.DataFrame(mk("S-01", 7, [420, 435, 428]) + mk("S-01", 14, [520, 535, 528]) + mk("S-01", 28, [690, 700, 705])
                     + mk("S-02", 28, [680, 695, 702]) + mk("S-03", 28, [710, 690, 688]) + mk("S-04", 28, [700, 712, 695]))
st.subheader("Cube register (enter 7, 14 and 28-day tests)")
ed = st.data_editor(st.session_state.get("cube_df", start), num_rows="dynamic", key=f"cube_ed_{st.session_state.get('cube_df_ver', 0)}", column_config={
    "Cast date": st.column_config.DateColumn(), "Age (days)": st.column_config.SelectboxColumn(options=[7, 14, 28])})
save_load("cube", "cube_df", ed, date_cols=("Cast date",))
t = cube_table(ed)
if t.empty:
    st.warning("Enter at least one complete row."); st.stop()
summ = sample_summary(t)
reqs = {7: r7, 14: r14}
early = early_check(summ, grade, reqs)
res28 = summ[summ["Age (days)"] == 28].sort_values("Sample")["Result (N/mm2)"].tolist()
acc = pd.DataFrame(cube_acceptance(grade, res28, sd or None)[0])
boxes = boxes_html(summ, grade, reqs, acc, sd or None)
retest = bool((summ["Check (within 15%)"] == "Retest").any())
concl = conclusion(early, acc, retest)

st.subheader("Results and acceptance by age")
st.markdown(boxes, unsafe_allow_html=True)
if retest:
    st.warning("Some samples have a cube more than 15% from the sample average. Review before submitting.")
for p in concl:
    st.write("- " + p)
st.subheader("Calculation table")
st.dataframe(t, hide_index=True)
st.subheader("Sample results")
st.dataframe(summ, hide_index=True)
st.subheader("Early-age checks (7 and 14 days)")
st.dataframe(early, hide_index=True)
st.subheader("28-day acceptance, IS 456 Table 11 (groups of 4 samples)")
if len(acc):
    st.dataframe(acc, hide_index=True)
else:
    st.info("Needs at least 4 samples tested at 28 days.")

with st.expander("Signatories"):
    x, y, z = st.columns(3)
    names = [x.text_input("Prepared by (name, designation)", ""), y.text_input("Checked by", ""), z.text_input("Approved by", "")]
logo = None
if logo_file:
    logo = f"data:{logo_file.type};base64," + base64.b64encode(logo_file.getvalue()).decode()
info = {"Project": project, "Contract no.": contract, "Report ref.": ref, "Contractor": contractor, "Submitted to": to,
        "Structure": structure, "Concrete grade": f"M{grade}", "Cement / mix": cement, "Curing": curing,
        "Testing laboratory": lab, "Machine / calibration": machine, "Report date": date.today().strftime("%d %b %Y")}
body = report_body(info, t, summ, early, acc, boxes, concl, names)
title = "Concrete Cube Test Report"
page, printable = shell(title, body, logo), shell(title, body, logo, autoprint=True)
xl = BytesIO()
with pd.ExcelWriter(xl, engine="openpyxl") as w:
    t.to_excel(w, sheet_name="Calculation table", index=False)
    summ.to_excel(w, sheet_name="Sample results", index=False)
    early.to_excel(w, sheet_name="Early-age checks", index=False)
    acc.to_excel(w, sheet_name="Acceptance", index=False)

with top:
    p, q, r = st.columns(3)
    with p:
        js = json.dumps(printable).replace("</", "<\\/")
        show_html("<button onclick='go()' style=\"font:600 15px Arial;background:#13294B;color:#fff;border:0;"
                  "border-radius:6px;padding:10px 18px;cursor:pointer;width:100%\">Print / Save as PDF</button>"
                  f"<script>function go(){{var w=window.open('','_blank');w.document.write({js});w.document.close();}}</script>", 48)
    q.download_button("Download report (HTML)", page, "cube_report.html", mime="text/html")
    r.download_button("Download data (Excel)", xl.getvalue(), "cube_data.xlsx")
with st.expander("Preview printable report"):
    show_html(page, 1000)
