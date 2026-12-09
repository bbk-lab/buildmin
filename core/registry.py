"""BuildMinAI - one registry for the whole construction chain.

Add a tool or a whole module here and the sidebar, home page, search and roadmap all pick it up.
A tool is LIVE automatically when its page file exists in the app folder, so a planned tool flips to live by
simply adding its file under pages/.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Tool:
    name: str
    icon: str            # Material Symbols name
    desc: str
    page: str | None = None
    keywords: str = ""

    @property
    def live(self) -> bool:
        return bool(self.page) and (ROOT / self.page).exists()


@dataclass(frozen=True)
class Stage:
    key: str
    title: str
    blurb: str
    icon: str
    tools: tuple = field(default_factory=tuple)


T = Tool
STAGES = (
    Stage("estimate", "Estimate and tender", "Price the work and compare bids.", "request_quote", (
        T("Rate analysis builder", "calculate", "Labour, material, equipment, overheads, profit and VAT", "pages/2_Rate_Analysis.py", "rate dar dsr"),
        T("Bid comparison", "gavel", "Rate-wise comparison, ranking and missing rates", "pages/28_Bid_Comparison.py", "tender l1 evaluation"),
        T("BOQ extractor with OCR", "document_scanner", "Read BOQs from scanned PDFs"),
        T("Rate suggestions", "lightbulb", "Suggest rates from past projects"),
        T("Ask tender documents", "forum", "Search tender documents and answer questions"),
    )),
    Stage("billing", "Billing and cost control", "Measure, certify and pay.", "receipt_long", (
        T("BOQ reconciliation", "fact_check", "Compare BOQ quantities with executed site work", "pages/1_BOQ_Reconciliation.py", "boq progress executed"),
        T("IPC / running bill", "receipt_long", "Payment certificate with retention, advance and tax", "pages/7_IPC_Running_Bill.py", "ipc ra bill invoice"),
        T("Measurement book", "straighten", "L x B x D entries with deductions and abstracts", "pages/8_Measurement_Book.py", "mb"),
        T("Variation orders", "difference", "Additions and omissions against the contract limit", "pages/9_Variation_Orders.py", "vo change order"),
        T("BOQ version comparison", "compare_arrows", "Differences in quantity, rate and value", "pages/10_BOQ_Compare.py", "revision"),
        T("Price adjustment", "price_change", "Index-based escalation for each billing period", "pages/27_Price_Adjustment.py", "escalation index"),
    )),
    Stage("site", "Site control", "Plan the work and record what happened.", "engineering", (
        T("Daily progress report", "description", "Work done, labour, plant and materials", "pages/11_Daily_Progress_Report.py", "dpr manpower equipment log"),
        T("S-curve and look-ahead", "show_chart", "Planned against actual progress and SPI", "pages/13_S_Curve.py", "spi schedule"),
        T("CPM scheduler", "account_tree", "Critical path, float and Gantt chart", "pages/14_CPM_Scheduler.py", "programme gantt"),
        T("Site registers", "assignment", "RFI, submittal, NCR and inspection requests", "pages/15_Site_Registers.py", "rfi ncr inspection"),
        T("Delay and EOT", "timer", "Concurrent delay and extension of time days", "pages/16_Delay_EOT.py", "eot claim"),
        T("Photo log", "photo_camera", "GPS and date from photos, printable sheet", "pages/17_Photo_Log.py", "geotag exif"),
    )),
    Stage("materials", "Materials and store", "Know what came in, what went out and what it costs.", "inventory_2", (
        T("Cement and steel reconciliation", "balance", "Theoretical against actual consumption", "pages/30_Cement_Steel_Reconciliation.py", "stock wastage"),
        T("Material approval register", "verified", "Submittals from request to approval, with overdue alerts", "pages/29_Material_Approval_Register.py", "mar submittal"),
        T("Material price tracker", "trending_up", "Landed rates, spikes and escalation", "pages/18_Material_Price_Tracker.py", "price"),
        T("Equipment hire rates", "construction", "Dry and wet hourly cost, breakeven and standby", "pages/19_Equipment_Hire_Rates.py", "plant machinery"),
        T("Store ledger", "local_shipping", "Receipts, issues and balances by store"),
    )),
    Stage("qaqc", "Quality (QA/QC)", "Prove the work meets the specification.", "science", (
        T("Concrete cube strength", "science", "IS 456 acceptance and early-age check", "pages/3_Concrete_Cube_QAQC.py", "cube compressive"),
        T("Field density and compaction", "layers", "Sand replacement and core cutter tests", "pages/26_Field_Density_Compaction.py", "proctor mdd"),
        T("Marshall and bitumen logs", "thermostat", "Marshall stability, flow and volumetrics"),
    )),
    Stage("design", "Structural design", "Size and check the structure.", "foundation", (
        T("RCC beam, slab, column, footing", "foundation", "IS 456 limit state design with checks", "pages/21_RCC_Structural_Design.py", "rcc"),
        T("Bar bending schedule", "view_week", "BBS from upload or AI, shapes and cutting plan", "pages/4_Bar_Bending_Schedule.py", "bbs rebar"),
        T("Concrete mix design", "science", "IS 10262 proportioning and moisture correction", "pages/22_Concrete_Mix_Design.py", "mix"),
        T("Retaining wall", "stairs", "Overturning, sliding, bearing and stem steel", "pages/23_Retaining_Wall.py", "rankine"),
        T("Seismic base shear", "vibration", "IS 1893 and NBC 105 storey forces", "pages/24_Seismic_Base_Shear.py", "earthquake"),
        T("Culvert hydraulics", "water_drop", "Rational method and Manning sizing", "pages/12_Culvert_Hydraulics.py", "drainage"),
        T("Pavement design", "road", "Flexible pavement layer thickness"),
    )),
    Stage("road", "Road and survey", "Set out and measure the alignment.", "route", (
        T("Road curve and chainage", "route", "Curve elements, PC/PT, deflection and station arithmetic", "pages/6_Road_Curve_Chainage.py", "horizontal curve chainage"),
        T("Vertical curve and superelevation", "landscape", "Parabolic curves, sight distance and runoff", "pages/25_Vertical_Curve_Superelevation.py", "grade crest sag"),
        T("Earthwork volume", "terrain", "Cut and fill by average end area", "pages/5_Earthwork_Volume.py", "cross section"),
        T("Coordinate conversion", "my_location", "WGS84, UTM and Nepal MUTM with round-trip check", "pages/32_Coordinate_Conversion.py", "utm gps dgps"),
        T("CSV to DXF / KML", "upload_file", "Survey points to CAD and Google Earth", "pages/31_CSV_to_DXF_KML.py", "survey points"),
    )),
    Stage("bim", "BIM and AI", "Models, checks and assistants.", "view_in_ar", (
        T("BIM execution plan", "assignment_turned_in", "Generate a BEP as a Word document", "pages/33_BIM_Execution_Plan.py", "bep iso 19650"),
        T("IFC viewer", "view_in_ar", "Open and inspect IFC models in the browser"),
        T("Quantity take-off from IFC", "pin", "Quantities from the model into your BOQ"),
        T("Model checker", "rule", "Check models against information rules"),
        T("Voice note to daily report", "mic", "Speak the day's work, get a report"),
    )),
    Stage("data", "Data and templates", "Reference rates and ready-made packs.", "folder_copy", (
        T("Template store", "folder_copy", "Formula-ready Excel and printable packs", "pages/20_Template_Store.py", "excel pdf"),
        T("District rate database", "database", "Published district rates by fiscal year"),
    )),
    Stage("finance", "Financial manager", "Cashflow, payments and budget. Coming next.", "account_balance", (
        T("Cashflow and ledger", "account_balance_wallet", "Project cash in and out, linked to bills"),
        T("Subcontractor payments", "payments", "Work orders, bills and payouts"),
        T("Retention tracker", "lock_clock", "Retention held and released by contract"),
        T("Cost against budget", "savings", "Budget, committed cost and variance"),
    )),
)

STAGE_BY_KEY = {s.key: s for s in STAGES}

# "Start with a task": plain-language jobs mapped to tools
TASKS = (
    ("Prepare a running bill", "IPC / running bill"),
    ("Compare site work with the BOQ", "BOQ reconciliation"),
    ("Check concrete cube results", "Concrete cube strength"),
    ("Test field compaction", "Field density and compaction"),
    ("Reconcile cement and steel", "Cement and steel reconciliation"),
    ("Update the site programme", "CPM scheduler"),
    ("Write today's site report", "Daily progress report"),
    ("Build a rate for a BOQ item", "Rate analysis builder"),
)


def all_tools():
    return [(s, t) for s in STAGES for t in s.tools]


def find(name: str):
    for s, t in all_tools():
        if t.name == name:
            return s, t
    return None, None


def by_page(path: str):
    """Look up a tool from a page file path (as given by __file__)."""
    base = Path(path).name
    for s, t in all_tools():
        if t.page and Path(t.page).name == base:
            return s, t
    return None, None


def counts():
    tools = [t for _, t in all_tools()]
    live = sum(1 for t in tools if t.live)
    return live, len(tools) - live


def search(query: str, limit: int = 8):
    q = query.strip().lower()
    if not q:
        return []
    out = []
    for s, t in all_tools():
        if t.live and (q in t.name.lower() or q in t.desc.lower() or q in t.keywords.lower() or q in s.title.lower()):
            out.append((s, t))
    return out[:limit]