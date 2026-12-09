
import streamlit as st
import pandas as pd
import pdfplumber
import re
from io import BytesIO


# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="BuildMinAI",
    page_icon="🏗️",
    layout="wide"
)

st.title("🏗️ BuildMinAI")
st.subheader("Construction Intelligence Platform")

st.caption(
    "BOQ Management | PDF Extraction | "
    "Quantity Reconciliation | Progress Monitoring"
)

st.divider()


# =====================================================
# 2. HELPER FUNCTIONS
# =====================================================

def clean_number(value):

    if pd.isna(value):
        return None

    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip()

    text = (
        text.replace(",", "")
        .replace("NPR", "")
        .replace("Rs.", "")
        .replace("Rs", "")
        .replace(" ", "")
    )

    if text in ["", "-", "—", "None", "nan"]:
        return None

    negative = text.startswith("(") and text.endswith(")")

    if negative:
        text = text[1:-1]

    match = re.search(r"-?\d+(?:\.\d+)?", text)

    if not match:
        return None

    number = float(match.group())

    return -abs(number) if negative else number


def find_column(columns, keywords):

    for column in columns:

        name = str(column).lower().strip()

        for keyword in keywords:

            if keyword in name:
                return column

    return None


def detect_index(columns, keywords):

    found = find_column(columns, keywords)

    if found in columns:
        return columns.index(found)

    return 0


def extract_pdf_tables(pdf_file):

    extracted_tables = []

    with pdfplumber.open(pdf_file) as pdf:

        for page_number, page in enumerate(
            pdf.pages,
            start=1
        ):

            tables = page.extract_tables()

            for table in tables:

                if not table:
                    continue

                table = [
                    row for row in table
                    if row and any(
                        cell is not None and str(cell).strip()
                        for cell in row
                    )
                ]

                if len(table) < 2:
                    continue

                headers = []

                for index, heading in enumerate(table[0]):

                    if heading is None or not str(heading).strip():
                        heading = f"Column_{index + 1}"

                    headers.append(str(heading).strip())

                unique_headers = []
                counts = {}

                for heading in headers:

                    counts[heading] = counts.get(heading, 0) + 1

                    if counts[heading] > 1:
                        heading = f"{heading}_{counts[heading]}"

                    unique_headers.append(heading)

                rows = []

                for row in table[1:]:

                    row = list(row)

                    row = row[:len(unique_headers)]

                    if len(row) < len(unique_headers):
                        row.extend(
                            [None] * (
                                len(unique_headers) - len(row)
                            )
                        )

                    rows.append(row)

                if rows:

                    page_df = pd.DataFrame(
                        rows,
                        columns=unique_headers
                    )

                    page_df["PDF Page"] = page_number

                    extracted_tables.append(page_df)

    if not extracted_tables:
        return pd.DataFrame()

    return pd.concat(
        extracted_tables,
        ignore_index=True
    )


def create_excel_report(
    original_boq,
    analysis,
    unit_summary,
    status_summary
):

    output = BytesIO()

    with pd.ExcelWriter(
        output,
        engine="openpyxl"
    ) as writer:

        original_boq.to_excel(
            writer,
            sheet_name="BOQ Data",
            index=False
        )

        analysis.to_excel(
            writer,
            sheet_name="BOQ Reconciliation",
            index=False
        )

        unit_summary.to_excel(
            writer,
            sheet_name="Unit Progress",
            index=False
        )

        status_summary.to_excel(
            writer,
            sheet_name="Work Status",
            index=False
        )

    output.seek(0)

    return output.getvalue()


# =====================================================
# 3. FILE UPLOAD
# =====================================================

st.header("Upload BOQ Document")

uploaded_file = st.file_uploader(
    "Choose your BOQ file",
    type=["xlsx", "xls", "csv", "pdf"]
)

if uploaded_file is None:

    st.info("Upload a BOQ document to start.")

    st.stop()


# =====================================================
# 4. READ EXCEL, CSV OR PDF
# =====================================================

file_name = uploaded_file.name.lower()

try:

    if file_name.endswith(".pdf"):

        st.header("PDF Table Extraction")

        with st.spinner("Reading PDF tables..."):

            df = extract_pdf_tables(uploaded_file)

        if df.empty:

            st.error(
                "No PDF tables were detected. "
                "This PDF may be scanned or have a complex layout. "
                "OCR support will be added separately."
            )

            st.stop()

        st.success(
            f"Successfully extracted {len(df)} rows."
        )

        st.subheader("Review Extracted PDF Data")

        df = st.data_editor(
            df,
            use_container_width=True,
            num_rows="dynamic",
            key="pdf_data_editor"
        )

        pdf_output = BytesIO()

        with pd.ExcelWriter(
            pdf_output,
            engine="openpyxl"
        ) as writer:

            df.to_excel(
                writer,
                sheet_name="Extracted BOQ",
                index=False
            )

        st.download_button(
            "Download Extracted PDF as Excel",
            data=pdf_output.getvalue(),
            file_name="BuildMinAI_Extracted_BOQ.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    elif file_name.endswith(".csv"):

        df = pd.read_csv(uploaded_file)

    else:

        excel_file = pd.ExcelFile(uploaded_file)

        sheet_name = st.selectbox(
            "Select Excel Worksheet",
            excel_file.sheet_names
        )

        df = pd.read_excel(
            excel_file,
            sheet_name=sheet_name
        )

except Exception as error:

    st.error(f"File reading error: {error}")

    st.stop()


if df.empty:

    st.error("The uploaded document contains no data.")

    st.stop()


# =====================================================
# 5. BOQ COLUMN CONFIGURATION
# =====================================================

st.divider()

st.header("BOQ Column Configuration")

columns = list(df.columns)

col1, col2 = st.columns(2)

with col1:

    description_col = st.selectbox(
        "Item Description",
        columns,
        index=detect_index(
            columns,
            ["description", "particular", "work item"]
        )
    )

    unit_col = st.selectbox(
        "Unit",
        columns,
        index=detect_index(
            columns,
            ["unit"]
        )
    )

with col2:

    quantity_col = st.selectbox(
        "BOQ Quantity",
        columns,
        index=detect_index(
            columns,
            ["quantity", "qty"]
        )
    )

    rate_col = st.selectbox(
        "Rate (NPR)",
        columns,
        index=detect_index(
            columns,
            ["rate", "unit price"]
        )
    )


# =====================================================
# 6. PREPARE BOQ
# =====================================================

boq = pd.DataFrame()

boq["Description"] = (
    df[description_col].fillna("").astype(str)
)

boq["Unit"] = (
    df[unit_col].fillna("").astype(str).str.strip()
)

boq["BOQ Quantity"] = (
    df[quantity_col].apply(clean_number)
)

boq["Rate (NPR)"] = (
    df[rate_col].apply(clean_number)
)

boq["BOQ Amount (NPR)"] = (
    boq["BOQ Quantity"] * boq["Rate (NPR)"]
)


# =====================================================
# 7. EXECUTED QUANTITY EDITOR
# =====================================================

st.divider()

st.header("Site Quantity Reconciliation")

st.write(
    "Enter the actual executed quantity for each BOQ item."
)

# Preserve user-entered values across Streamlit reruns
source_signature = (
    uploaded_file.name,
    uploaded_file.size,
    tuple(map(str, df.columns)),
    len(df)
)

if  st.session_state.get("source_signature") != source_signature:
    st.session_state["saved_boq_data"] = boq.copy()
    st.session_state["boq_calculated"] = False

    boq["Executed Quantity"] = 0.0

    st.session_state["boq_editor_data"] = boq.copy()

    st.session_state["source_signature"] = source_signature

editor_data = st.session_state["boq_editor_data"]


# =====================================================
# SITE QUANTITY ENTRY WITH DONE BUTTON
# =====================================================

if "saved_boq_data" not in st.session_state:
    st.session_state["saved_boq_data"] = editor_data.copy()

if "boq_editor_data" not in st.session_state:
    st.session_state["boq_editor_data"] = editor_data.copy()

edited_boq = st.data_editor(
    st.session_state["boq_editor_data"],
    use_container_width=True,
    num_rows="dynamic",
    key="site_quantity_editor",
    column_config={
        "Executed Quantity": st.column_config.NumberColumn(
            "Executed Quantity",
            min_value=0,
            step=0.01,
            format="%.2f"
        )
    }
)

# Keep the latest entries without calculating the report
st.session_state["boq_editor_data"] = edited_boq.copy()

done_clicked = st.button(
    "Done — Save & Calculate",
    type="primary",
    use_container_width=True
)

if done_clicked:
    st.session_state["saved_boq_data"] = edited_boq.copy()
    st.session_state["boq_calculated"] = True
    st.success("Site quantities saved successfully!")
    st.rerun()

# Use only saved data for calculations
if not st.session_state.get("boq_calculated", False):
    st.info(
        "Enter all site quantities and click Done — Save & Calculate "
        "to update your dashboard."
    )
    st.stop()

edited_boq = st.session_state["saved_boq_data"].copy()



# =====================================================
# 8. CALCULATE QUANTITIES AND AMOUNTS
# =====================================================

analysis = edited_boq.copy()

analysis["BOQ Quantity"] = (
    analysis["BOQ Quantity"].apply(clean_number)
)

analysis["Rate (NPR)"] = (
    analysis["Rate (NPR)"].apply(clean_number)
)

analysis["Executed Quantity"] = (
    analysis["Executed Quantity"].apply(clean_number).fillna(0)
)

analysis["BOQ Amount (NPR)"] = (
    analysis["BOQ Quantity"] * analysis["Rate (NPR)"]
)

analysis["Executed Amount (NPR)"] = (
    analysis["Executed Quantity"] * analysis["Rate (NPR)"]
)

analysis["Remaining Quantity"] = (
    analysis["BOQ Quantity"] - analysis["Executed Quantity"]
).clip(lower=0)

analysis["Over-executed Quantity"] = (
    analysis["Executed Quantity"] - analysis["BOQ Quantity"]
).clip(lower=0)

analysis["Remaining Amount (NPR)"] = (
    analysis["Remaining Quantity"] * analysis["Rate (NPR)"]
)

analysis["Over-executed Amount (NPR)"] = (
    analysis["Over-executed Quantity"] * analysis["Rate (NPR)"]
)

analysis["Progress (%)"] = (
    analysis["Executed Quantity"]
    .div(analysis["BOQ Quantity"].where(
        analysis["BOQ Quantity"] > 0
    ))
    .mul(100)
    .fillna(0)
)


# =====================================================
# 9. WORK STATUS
# =====================================================

def calculate_status(row):

    quantity = row["BOQ Quantity"]
    executed = row["Executed Quantity"]

    if pd.isna(quantity) or quantity <= 0:
        return "Review BOQ Quantity"

    if executed > quantity:
        return "Over-executed"

    if executed == quantity:
        return "Completed"

    if executed > 0:
        return "In Progress"

    return "Not Started"


analysis["Work Status"] = analysis.apply(
    calculate_status,
    axis=1
)


# =====================================================
# 10. FINANCIAL DASHBOARD
# =====================================================

st.divider()

st.header("BOQ Financial Dashboard")

valid = analysis[
    analysis["BOQ Quantity"].notna()
    & analysis["Rate (NPR)"].notna()
]

total_boq_value = valid["BOQ Amount (NPR)"].sum()

total_executed_value = valid["Executed Amount (NPR)"].sum()

total_remaining_value = valid["Remaining Amount (NPR)"].sum()

col1, col2, col3 = st.columns(3)

col1.metric(
    "Original BOQ Value",
    f"NPR {total_boq_value:,.2f}"
)

col2.metric(
    "Executed Value",
    f"NPR {total_executed_value:,.2f}"
)

col3.metric(
    "Remaining BOQ Value",
    f"NPR {total_remaining_value:,.2f}"
)

col4, col5, col6 = st.columns(3)

col4.metric("Total BOQ Items", len(analysis))

col5.metric(
    "Completed Items",
    int((analysis["Work Status"] == "Completed").sum())
)

col6.metric(
    "Over-executed Items",
    int((analysis["Work Status"] == "Over-executed").sum())
)


# =====================================================
# 11. OVERALL FINANCIAL PROGRESS
# =====================================================

st.divider()

st.header("Overall Project Progress")

if total_boq_value > 0:

    financial_progress = (
        total_executed_value / total_boq_value
    ) * 100

else:

    financial_progress = 0.0

st.metric(
    "Overall Financial Progress",
    f"{financial_progress:.2f}%"
)

st.progress(
    min(max(float(financial_progress), 0), 100) / 100
)

if financial_progress > 100:

    st.warning(
        "Executed financial value exceeds the original BOQ value."
    )


# =====================================================
# 12. ITEM-WISE PROGRESS
# =====================================================

st.divider()

st.header("Item-wise Progress")

progress_view = analysis[
    [
        "Description",
        "Unit",
        "BOQ Quantity",
        "Executed Quantity",
        "Remaining Quantity",
        "Progress (%)",
        "Work Status"
    ]
].copy()

st.dataframe(
    progress_view,
    use_container_width=True
)

for index, row in progress_view.iterrows():

    description = row["Description"]

    progress = float(row["Progress (%)"])

    st.write(
        f"**{description} — {progress:.2f}%**"
    )

    st.progress(
        min(max(progress, 0), 100) / 100
    )


# =====================================================
# 13. UNIT-WISE PROGRESS
# =====================================================

st.divider()

st.header("Unit-wise Progress")

unit_summary = (
    analysis.groupby("Unit", dropna=False)
    .agg(
        BOQ_Quantity=("BOQ Quantity", "sum"),
        Executed_Quantity=("Executed Quantity", "sum"),
        Remaining_Quantity=("Remaining Quantity", "sum"),
        Over_Executed_Quantity=("Over-executed Quantity", "sum"),
        BOQ_Value=("BOQ Amount (NPR)", "sum"),
        Executed_Value=("Executed Amount (NPR)", "sum")
    )
    .reset_index()
)

unit_summary["Progress (%)"] = (
    unit_summary["Executed_Quantity"]
    .div(unit_summary["BOQ_Quantity"].where(
        unit_summary["BOQ_Quantity"] > 0
    ))
    .mul(100)
    .fillna(0)
)

unit_summary.columns = [
    "Unit",
    "BOQ Quantity",
    "Executed Quantity",
    "Remaining Quantity",
    "Over-executed Quantity",
    "BOQ Value (NPR)",
    "Executed Value (NPR)",
    "Progress (%)"
]

st.dataframe(
    unit_summary,
    use_container_width=True
)


# =====================================================
# 14. DETAILED RECONCILIATION
# =====================================================

st.divider()

st.header("Complete BOQ Reconciliation")

st.dataframe(
    analysis,
    use_container_width=True
)


# =====================================================
# 15. WORK STATUS SUMMARY
# =====================================================

status_summary = (
    analysis["Work Status"]
    .value_counts()
    .rename_axis("Work Status")
    .reset_index(name="Number of Items")
)

st.divider()

st.header("Work Status Summary")

st.dataframe(
    status_summary,
    use_container_width=True
)


# =====================================================
# 16. EXCEL REPORT EXPORT
# =====================================================

st.divider()

st.header("Export Complete BOQ Report")

excel_report = create_excel_report(
    boq,
    analysis,
    unit_summary,
    status_summary
)

st.download_button(
    label="Download Complete BOQ Excel Report",
    data=excel_report,
    file_name="BuildMinAI_V06_BOQ_Report.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)


# =====================================================
# 17. FOOTER
# =====================================================

st.divider()

st.caption(
    "BuildMinAI V0.6 | Construction Intelligence Platform"
)

st.caption(
    "All quantities and financial calculations require "
    "engineering review and verification."
)
