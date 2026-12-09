"""Core data, calculations, SVG charts, and Excel/HTML template builders for Module H (Data & Templates)."""
from __future__ import annotations

import html
import io
import re
from datetime import date, timedelta
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pandas as pd

NAVY = "#13294B"
GOLD = "#FFD23F"
GREEN = "#126B52"
RED = "#9C2118"
SLATE = "#51627C"
BORDER = "#C9D3E0"

MATERIAL_CATEGORIES = [
    "Cement & Concrete",
    "Reinforcement & Steel",
    "Aggregates & Masonry",
    "Bitumen & Fuel",
    "Pipes & Geosynthetics",
    "Timber & Formwork",
]

EQUIPMENT_CATEGORIES = [
    "Earthmoving",
    "Compaction & Paving",
    "Concrete Plant",
    "Hauling & Lifting",
    "Power & Dewatering",
]


def default_material_prices(ref_date: date | None = None) -> pd.DataFrame:
    """Realistic civil engineering baseline vs current market price register (NPR)."""
    d = ref_date or date.today()
    rows = [
        {"Date": d, "Material": "OPC Cement (53 Grade)", "Category": "Cement & Concrete", "Unit": "bag (50 kg)", "Location": "Kathmandu", "Supplier": "Local Dealer", "Base Rate (NPR)": 760.0, "Current Rate (NPR)": 810.0, "Transport (NPR)": 25.0, "Alert Threshold (%)": 8.0, "Remarks": "Peak season demand"},
        {"Date": d, "Material": "PPC Cement", "Category": "Cement & Concrete", "Unit": "bag (50 kg)", "Location": "Kathmandu", "Supplier": "Local Dealer", "Base Rate (NPR)": 660.0, "Current Rate (NPR)": 685.0, "Transport (NPR)": 25.0, "Alert Threshold (%)": 8.0, "Remarks": "IS 1489 compliant"},
        {"Date": d, "Material": "TMT Rebar Fe500D (8-12 mm)", "Category": "Reinforcement & Steel", "Unit": "kg", "Location": "Birgunj", "Supplier": "Steel Mill", "Base Rate (NPR)": 98.0, "Current Rate (NPR)": 109.0, "Transport (NPR)": 4.5, "Alert Threshold (%)": 10.0, "Remarks": "Billet price increase"},
        {"Date": d, "Material": "TMT Rebar Fe500D (16-25 mm)", "Category": "Reinforcement & Steel", "Unit": "kg", "Location": "Birgunj", "Supplier": "Steel Mill", "Base Rate (NPR)": 96.0, "Current Rate (NPR)": 106.0, "Transport (NPR)": 4.5, "Alert Threshold (%)": 10.0, "Remarks": "Test certificate reqd"},
        {"Date": d, "Material": "Crushed Aggregate (20 mm)", "Category": "Aggregates & Masonry", "Unit": "m3", "Location": "Site Crusher", "Supplier": "Quarry A", "Base Rate (NPR)": 2350.0, "Current Rate (NPR)": 2450.0, "Transport (NPR)": 350.0, "Alert Threshold (%)": 10.0, "Remarks": "Gradation checked"},
        {"Date": d, "Material": "Washed River Sand", "Category": "Aggregates & Masonry", "Unit": "m3", "Location": "Chitwan", "Supplier": "River Quarry", "Base Rate (NPR)": 2200.0, "Current Rate (NPR)": 2520.0, "Transport (NPR)": 450.0, "Alert Threshold (%)": 10.0, "Remarks": "Monsoon restriction"},
        {"Date": d, "Material": "Bitumen VG-30 (Bulk)", "Category": "Bitumen & Fuel", "Unit": "kg", "Location": "Birgunj", "Supplier": "Import Depot", "Base Rate (NPR)": 118.0, "Current Rate (NPR)": 134.0, "Transport (NPR)": 6.0, "Alert Threshold (%)": 10.0, "Remarks": "Import parity shift"},
        {"Date": d, "Material": "High-Speed Diesel (HSD)", "Category": "Bitumen & Fuel", "Unit": "L", "Location": "Site Pump", "Supplier": "NOC Depot", "Base Rate (NPR)": 152.0, "Current Rate (NPR)": 160.0, "Transport (NPR)": 2.0, "Alert Threshold (%)": 5.0, "Remarks": "NOC revision"},
        {"Date": d, "Material": "1st Class Burnt Clay Bricks", "Category": "Aggregates & Masonry", "Unit": "1000 nos", "Location": "Kathmandu", "Supplier": "Kiln B", "Base Rate (NPR)": 16500.0, "Current Rate (NPR)": 16200.0, "Transport (NPR)": 1200.0, "Alert Threshold (%)": 8.0, "Remarks": "Off-season stock"},
        {"Date": d, "Material": "GI Gabion Wire Mesh (10x12 cm)", "Category": "Pipes & Geosynthetics", "Unit": "m2", "Location": "Pokhara", "Supplier": "Wire Works", "Base Rate (NPR)": 410.0, "Current Rate (NPR)": 435.0, "Transport (NPR)": 20.0, "Alert Threshold (%)": 8.0, "Remarks": "2.7 mm zinc coated"},
        {"Date": d, "Material": "RCC Hume Pipe 900 mm (NP3)", "Category": "Pipes & Geosynthetics", "Unit": "m", "Location": "Site Yard", "Supplier": "Pipe Factory", "Base Rate (NPR)": 11800.0, "Current Rate (NPR)": 12400.0, "Transport (NPR)": 850.0, "Alert Threshold (%)": 8.0, "Remarks": "2.5 m length"},
        {"Date": d, "Material": "Marine Plywood Shuttering (12 mm)", "Category": "Timber & Formwork", "Unit": "sheet", "Location": "Kathmandu", "Supplier": "Timber Mart", "Base Rate (NPR)": 2150.0, "Current Rate (NPR)": 2280.0, "Transport (NPR)": 60.0, "Alert Threshold (%)": 10.0, "Remarks": "8-10 reuses"},
    ]
    return pd.DataFrame(rows)


def default_material_history(ref_date: date | None = None) -> pd.DataFrame:
    """Multi-month material price history for trend tracking and escalation checks."""
    end = ref_date or date.today()
    series = {
        "OPC Cement (53 Grade)": [745.0, 760.0, 775.0, 790.0, 800.0, 810.0],
        "TMT Rebar Fe500D (8-12 mm)": [95.0, 98.0, 101.0, 105.0, 107.0, 109.0],
        "Bitumen VG-30 (Bulk)": [115.0, 118.0, 122.0, 126.0, 130.0, 134.0],
        "High-Speed Diesel (HSD)": [149.0, 152.0, 155.0, 158.0, 158.0, 160.0],
        "Washed River Sand": [2100.0, 2200.0, 2250.0, 2380.0, 2460.0, 2520.0],
    }
    rows = []
    for mat, vals in series.items():
        for idx, val in enumerate(vals):
            dt = end - timedelta(days=30 * (len(vals) - 1 - idx))
            rows.append({"Date": dt, "Material": mat, "Rate (NPR)": val})
    return pd.DataFrame(rows)


def compute_material_prices(df: pd.DataFrame) -> pd.DataFrame:
    """Compute landed rate, baseline variance, percentage change, and alert status."""
    if df is None or df.empty:
        return pd.DataFrame()
    out = df.copy()
    out = out[out["Material"].notna() & (out["Material"].astype(str).str.strip() != "")].reset_index(drop=True)
    if out.empty:
        return out
    for col in ("Base Rate (NPR)", "Current Rate (NPR)", "Transport (NPR)", "Alert Threshold (%)"):
        out[col] = pd.to_numeric(out.get(col, 0.0), errors="coerce").fillna(0.0)
    out["Alert Threshold (%)"] = out["Alert Threshold (%)"].where(out["Alert Threshold (%)"] > 0, 10.0)
    out["Landed Rate (NPR)"] = (out["Current Rate (NPR)"] + out["Transport (NPR)"]).round(2)
    out["Variance (NPR)"] = (out["Current Rate (NPR)"] - out["Base Rate (NPR)"]).round(2)
    base_safe = out["Base Rate (NPR)"].where(out["Base Rate (NPR)"] > 0)
    out["Variance (%)"] = ((out["Variance (NPR)"] / base_safe) * 100.0).fillna(0.0).round(2)

    def _status(row: pd.Series) -> str:
        pct = float(row["Variance (%)"])
        thr = float(row["Alert Threshold (%)"])
        if pct >= thr:
            return "Spike Alert"
        if pct <= -5.0:
            return "Price Drop"
        return "Normal"

    out["Status"] = out.apply(_status, axis=1)
    return out


def compute_material_impact(priced_df: pd.DataFrame, qty_df: pd.DataFrame) -> pd.DataFrame:
    """Compute baseline vs current landed cost impact for a project material basket."""
    if priced_df.empty or qty_df is None or qty_df.empty:
        return pd.DataFrame()
    q = qty_df.copy()
    q = q[q["Material"].notna() & (q["Material"].astype(str).str.strip() != "")].copy()
    q["Quantity"] = pd.to_numeric(q["Quantity"], errors="coerce").fillna(0.0)
    merged = q.merge(
        priced_df[["Material", "Unit", "Base Rate (NPR)", "Current Rate (NPR)", "Transport (NPR)", "Landed Rate (NPR)", "Variance (%)"]],
        on="Material",
        how="left",
    ).fillna(0.0)
    merged["Base Cost (NPR)"] = (merged["Quantity"] * merged["Base Rate (NPR)"]).round(2)
    merged["Current Landed Cost (NPR)"] = (merged["Quantity"] * merged["Landed Rate (NPR)"]).round(2)
    merged["Cost Escalation (NPR)"] = (merged["Current Landed Cost (NPR)"] - merged["Base Cost (NPR)"]).round(2)
    return merged


def default_equipment_rates() -> pd.DataFrame:
    """Standard civil construction plant and machinery hire rate catalog (NPR)."""
    rows = [
        {"Equipment": "Hydraulic Excavator (20T, 0.9 m3)", "Category": "Earthmoving", "Hire Basis": "Dry", "Unit": "hr", "Base Rate (NPR)": 3200.0, "Fuel (L/hr)": 16.0, "Fuel Price (NPR/L)": 160.0, "Operator (NPR/hr)": 350.0, "Maint (%)": 10.0, "Mobilization (NPR)": 28000.0, "Output (unit/hr)": 55.0, "Output Unit": "m3", "Remarks": "Earthwork & trenching"},
        {"Equipment": "Backhoe Loader (JCB 3DX)", "Category": "Earthmoving", "Hire Basis": "Wet", "Unit": "hr", "Base Rate (NPR)": 2600.0, "Fuel (L/hr)": 0.0, "Fuel Price (NPR/L)": 160.0, "Operator (NPR/hr)": 0.0, "Maint (%)": 0.0, "Mobilization (NPR)": 8000.0, "Output (unit/hr)": 22.0, "Output Unit": "m3", "Remarks": "Utility & trim works"},
        {"Equipment": "Motor Grader (140 HP)", "Category": "Earthmoving", "Hire Basis": "Dry", "Unit": "hr", "Base Rate (NPR)": 4100.0, "Fuel (L/hr)": 18.0, "Fuel Price (NPR/L)": 160.0, "Operator (NPR/hr)": 420.0, "Maint (%)": 12.0, "Mobilization (NPR)": 32000.0, "Output (unit/hr)": 220.0, "Output Unit": "m2", "Remarks": "Subgrade & GSB"},
        {"Equipment": "Vibratory Soil Compactor (10T)", "Category": "Compaction & Paving", "Hire Basis": "Dry", "Unit": "hr", "Base Rate (NPR)": 2400.0, "Fuel (L/hr)": 11.0, "Fuel Price (NPR/L)": 160.0, "Operator (NPR/hr)": 300.0, "Maint (%)": 10.0, "Mobilization (NPR)": 20000.0, "Output (unit/hr)": 180.0, "Output Unit": "m2", "Remarks": "Embankment & base"},
        {"Equipment": "Tandem Asphalt Roller (9T)", "Category": "Compaction & Paving", "Hire Basis": "Wet", "Unit": "hr", "Base Rate (NPR)": 4400.0, "Fuel (L/hr)": 0.0, "Fuel Price (NPR/L)": 160.0, "Operator (NPR/hr)": 0.0, "Maint (%)": 0.0, "Mobilization (NPR)": 22000.0, "Output (unit/hr)": 240.0, "Output Unit": "m2", "Remarks": "Asphalt compaction"},
        {"Equipment": "Wheel Loader (3.0 m3)", "Category": "Earthmoving", "Hire Basis": "Dry", "Unit": "hr", "Base Rate (NPR)": 3100.0, "Fuel (L/hr)": 14.0, "Fuel Price (NPR/L)": 160.0, "Operator (NPR/hr)": 320.0, "Maint (%)": 10.0, "Mobilization (NPR)": 22000.0, "Output (unit/hr)": 75.0, "Output Unit": "m3", "Remarks": "Stockpile loading"},
        {"Equipment": "Tipper Truck (16 m3 / 10-Wheel)", "Category": "Hauling & Lifting", "Hire Basis": "Dry", "Unit": "day", "Base Rate (NPR)": 11500.0, "Fuel (L/hr)": 8.5, "Fuel Price (NPR/L)": 160.0, "Operator (NPR/hr)": 250.0, "Maint (%)": 8.0, "Mobilization (NPR)": 5000.0, "Output (unit/hr)": 14.0, "Output Unit": "m3", "Remarks": "5 km average haul"},
        {"Equipment": "Concrete Transit Mixer (6 m3)", "Category": "Concrete Plant", "Hire Basis": "Wet", "Unit": "day", "Base Rate (NPR)": 18500.0, "Fuel (L/hr)": 0.0, "Fuel Price (NPR/L)": 160.0, "Operator (NPR/hr)": 0.0, "Maint (%)": 0.0, "Mobilization (NPR)": 6000.0, "Output (unit/hr)": 6.0, "Output Unit": "m3", "Remarks": "Site concrete haul"},
        {"Equipment": "Concrete Pump (45 m3/hr)", "Category": "Concrete Plant", "Hire Basis": "Wet", "Unit": "day", "Base Rate (NPR)": 28000.0, "Fuel (L/hr)": 0.0, "Fuel Price (NPR/L)": 160.0, "Operator (NPR/hr)": 0.0, "Maint (%)": 0.0, "Mobilization (NPR)": 15000.0, "Output (unit/hr)": 22.0, "Output Unit": "m3", "Remarks": "Slab & bridge pour"},
        {"Equipment": "Mobile Crane (25T)", "Category": "Hauling & Lifting", "Hire Basis": "Wet", "Unit": "month", "Base Rate (NPR)": 420000.0, "Fuel (L/hr)": 0.0, "Fuel Price (NPR/L)": 160.0, "Operator (NPR/hr)": 0.0, "Maint (%)": 0.0, "Mobilization (NPR)": 35000.0, "Output (unit/hr)": 1.0, "Output Unit": "shift", "Remarks": "Girder & rebar yard"},
        {"Equipment": "Diesel Generator (125 kVA)", "Category": "Power & Dewatering", "Hire Basis": "Dry", "Unit": "month", "Base Rate (NPR)": 145000.0, "Fuel (L/hr)": 13.0, "Fuel Price (NPR/L)": 160.0, "Operator (NPR/hr)": 180.0, "Maint (%)": 6.0, "Mobilization (NPR)": 12000.0, "Output (unit/hr)": 100.0, "Output Unit": "kW", "Remarks": "Batching & camp power"},
        {"Equipment": "Dewatering Mud Pump (10 HP)", "Category": "Power & Dewatering", "Hire Basis": "Dry", "Unit": "day", "Base Rate (NPR)": 1800.0, "Fuel (L/hr)": 2.2, "Fuel Price (NPR/L)": 160.0, "Operator (NPR/hr)": 120.0, "Maint (%)": 5.0, "Mobilization (NPR)": 2500.0, "Output (unit/hr)": 45.0, "Output Unit": "m3", "Remarks": "Foundation pit"},
    ]
    return pd.DataFrame(rows)


def compute_equipment_rates(df: pd.DataFrame, hrs_per_day: float = 8.0, hrs_per_month: float = 200.0) -> pd.DataFrame:
    """Normalize dry/wet equipment hire rates to an effective hourly operating cost & unit output cost."""
    if df is None or df.empty:
        return pd.DataFrame()
    out = df.copy()
    out = out[out["Equipment"].notna() & (out["Equipment"].astype(str).str.strip() != "")].reset_index(drop=True)
    if out.empty:
        return out

    num_cols = ["Base Rate (NPR)", "Fuel (L/hr)", "Fuel Price (NPR/L)", "Operator (NPR/hr)", "Maint (%)", "Mobilization (NPR)", "Output (unit/hr)"]
    for col in num_cols:
        out[col] = pd.to_numeric(out.get(col, 0.0), errors="coerce").fillna(0.0)

    hrs_per_day = max(float(hrs_per_day), 1.0)
    hrs_per_month = max(float(hrs_per_month), 1.0)

    def _base_hr(row: pd.Series) -> float:
        unit = str(row.get("Unit", "hr")).strip().lower()
        base = float(row["Base Rate (NPR)"])
        if unit == "day":
            return base / hrs_per_day
        if unit == "month":
            return base / hrs_per_month
        return base

    out["Base Hourly (NPR)"] = out.apply(_base_hr, axis=1).round(2)
    is_dry = out["Hire Basis"].astype(str).str.strip().str.lower() == "dry"
    out["Fuel Cost (NPR/hr)"] = (out["Fuel (L/hr)"] * out["Fuel Price (NPR/L)"]).where(is_dry, 0.0).round(2)
    out["Operator Cost (NPR/hr)"] = out["Operator (NPR/hr)"].where(is_dry, 0.0).round(2)
    out["Maint Cost (NPR/hr)"] = (out["Base Hourly (NPR)"] * out["Maint (%)"] / 100.0).where(is_dry, 0.0).round(2)
    out["All-In Hourly (NPR)"] = (
        out["Base Hourly (NPR)"] + out["Fuel Cost (NPR/hr)"] + out["Operator Cost (NPR/hr)"] + out["Maint Cost (NPR/hr)"]
    ).round(2)
    out_safe = out["Output (unit/hr)"].where(out["Output (unit/hr)"] > 0)
    out["Unit Work Cost (NPR/unit)"] = (out["All-In Hourly (NPR)"] / out_safe).fillna(0.0).round(2)
    return out


def compute_fleet_deployment(rates_df: pd.DataFrame, fleet_df: pd.DataFrame, standby_pct: float = 65.0) -> pd.DataFrame:
    """Estimate total fleet deployment cost across working, standby/idle, and mobilization."""
    if rates_df.empty or fleet_df is None or fleet_df.empty:
        return pd.DataFrame()
    fl = fleet_df.copy()
    fl = fl[fl["Equipment"].notna() & (fl["Equipment"].astype(str).str.strip() != "")].copy()
    for col in ("Nos", "Working Hrs/Unit", "Idle Hrs/Unit", "Mob Trips"):
        fl[col] = pd.to_numeric(fl.get(col, 0.0), errors="coerce").fillna(0.0)

    merged = fl.merge(
        rates_df[["Equipment", "Base Hourly (NPR)", "All-In Hourly (NPR)", "Mobilization (NPR)"]],
        on="Equipment",
        how="left",
    ).fillna(0.0)
    merged["Total Working Hrs"] = (merged["Nos"] * merged["Working Hrs/Unit"]).round(2)
    merged["Total Idle Hrs"] = (merged["Nos"] * merged["Idle Hrs/Unit"]).round(2)
    merged["Working Cost (NPR)"] = (merged["Total Working Hrs"] * merged["All-In Hourly (NPR)"]).round(2)
    merged["Standby Cost (NPR)"] = (
        merged["Total Idle Hrs"] * merged["Base Hourly (NPR)"] * (float(standby_pct) / 100.0)
    ).round(2)
    merged["Mob Cost (NPR)"] = (merged["Mob Trips"] * merged["Mobilization (NPR)"]).round(2)
    merged["Total Cost (NPR)"] = (
        merged["Working Cost (NPR)"] + merged["Standby Cost (NPR)"] + merged["Mob Cost (NPR)"]
    ).round(2)
    return merged


def bar_comparison_svg(labels: list[str], values: list[float], title: str = "", unit: str = "", w: int = 660) -> str:
    """Simple clean horizontal bar SVG chart for printable HTML/PDF reports."""
    if not labels:
        return ""
    max_v = max((abs(v) for v in values), default=1.0) or 1.0
    left_pad = 195
    right_pad = 85
    bar_w = w - left_pad - right_pad
    rh = 24
    top = 26 if title else 8
    rows = []
    if title:
        rows.append(f'<text x="4" y="16" font-size="12" font-weight="700" fill="{NAVY}">{html.escape(title)}</text>')
    for idx, (lbl, val) in enumerate(zip(labels, values)):
        y = top + idx * rh
        width = max(2.0, bar_w * abs(val) / max_v)
        color = RED if val > 0 and unit == "%" and val >= 10 else (GREEN if val < 0 and unit == "%" else NAVY)
        rows.append(
            f'<text x="4" y="{y + 13}" font-size="10" fill="{NAVY}">{html.escape(str(lbl)[:30])}</text>'
            f'<rect x="{left_pad}" y="{y + 2}" width="{width:.1f}" height="14" rx="2" fill="{color}"/>'
            f'<text x="{left_pad + width + 6:.1f}" y="{y + 13}" font-size="10" fill="{SLATE}">{val:,.1f}{html.escape(unit)}</text>'
        )
    h = top + rh * len(labels) + 8
    return f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w}px" font-family="Arial">{"".join(rows)}</svg>'


def trend_line_svg(dates: list[str], series: dict[str, list[tuple[int, float]]], w: int = 660, h: int = 230) -> str:
    """Multi-series SVG line chart for price history in printable reports."""
    if not dates or not series:
        return ""
    all_vals = [v for pts in series.values() for _, v in pts]
    if not all_vals:
        return ""
    ymin, ymax = min(all_vals) * 0.95, max(all_vals) * 1.05
    if ymax <= ymin:
        ymax = ymin + 1.0
    L, R, T, B = 56, 16, 18, 42
    n = max(len(dates) - 1, 1)
    X = lambda i: L + (w - L - R) * i / n
    Y = lambda v: T + (h - T - B) * (1 - (v - ymin) / (ymax - ymin))
    palette = [NAVY, RED, GREEN, "#D97706", "#6D28D9"]
    grid = ""
    for step in range(5):
        val = ymin + (ymax - ymin) * step / 4
        y = Y(val)
        grid += f'<line x1="{L}" x2="{w - R}" y1="{y:.1f}" y2="{y:.1f}" stroke="{BORDER}"/>'
        grid += f'<text x="4" y="{y + 3:.1f}" font-size="9" fill="{SLATE}">{val:,.0f}</text>'
    xlabels = "".join(
        f'<text x="{X(i) - 18:.1f}" y="{h - 22}" font-size="9" fill="{SLATE}">{html.escape(d)}</text>'
        for i, d in enumerate(dates)
    )
    lines = ""
    for idx, (name, pts) in enumerate(series.items()):
        color = palette[idx % len(palette)]
        coord = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in pts)
        lines += f'<polyline points="{coord}" fill="none" stroke="{color}" stroke-width="2.2"/>'
        lines += f'<text x="{L + (idx % 3) * 195}" y="{h - 6}" font-size="9.5" fill="{color}">■ {html.escape(name[:26])}</text>'
    return f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w}px" font-family="Arial">{grid}{xlabels}{lines}</svg>'


# ==============================================================================
# ENGINEERING TEMPLATE CATALOG & WORKBOOK GENERATOR
# ==============================================================================

TEMPLATE_CATALOG: list[dict[str, Any]] = [
    {
        "id": "boq_master",
        "title": "Civil BOQ & Cost Estimate Master",
        "category": "BOQ & Cost",
        "standard": "FIDIC / PPMO Standard",
        "page_link": "pages/1_BOQ_Reconciliation.py",
        "page_label": "Open BOQ Reconciliation",
        "summary": "Bill of Quantities template with item codes, units, quantities, rates, live Amount (=Qty*Rate) formulas, and division summary.",
        "columns": ["Item No", "Description", "Unit", "Quantity", "Rate (NPR)", "Amount (NPR)", "Spec Ref"],
        "rows": [
            ["1.01", "Clearing and grubbing including root removal", "m2", 5000, 38, "=D6*E6", "Sec 201"],
            ["1.02", "Roadway excavation in ordinary soil", "m3", 8000, 295, "=D7*E7", "Sec 901"],
            ["1.03", "Embankment compaction in 200 mm layers", "m3", 12000, 610, "=D8*E8", "Sec 905"],
            ["2.01", "Granular subbase (GSB) grading I", "m3", 2500, 3150, "=D9*E9", "Sec 1201"],
            ["3.01", "RCC Hume pipe culvert 900 mm dia NP3", "m", 90, 15400, "=D10*E10", "Sec 701"],
            ["4.01", "Coursed rubble stone masonry 1:4 cement mortar", "m3", 600, 12150, "=D11*E11", "Sec 2600"],
        ],
        "total_col": 6,
    },
    {
        "id": "rate_analysis",
        "title": "Unit Rate Analysis Breakdown (DOR / FIDIC)",
        "category": "BOQ & Cost",
        "standard": "DOR Norms / PPMO",
        "page_link": "pages/2_Rate_Analysis.py",
        "page_label": "Open Rate Analysis Builder",
        "summary": "Resource build-up for Labour, Material, and Equipment per unit of work with Direct Cost, 15% Overhead, 10% Profit, and 13% VAT formulas.",
        "columns": ["Type", "Resource", "Unit", "Qty per unit", "Rate (NPR)", "Amount (NPR)"],
        "rows": [
            ["Labour", "Skilled mason / carpenter", "day", 0.25, 1800, "=D6*E6"],
            ["Labour", "Unskilled helper", "day", 0.85, 1200, "=D7*E7"],
            ["Material", "OPC Cement (53 Grade)", "bag", 6.40, 810, "=D8*E8"],
            ["Material", "Washed River Sand", "m3", 0.45, 2520, "=D9*E9"],
            ["Material", "Crushed Aggregate (20 mm)", "m3", 0.90, 2450, "=D10*E10"],
            ["Equipment", "Concrete mixer & vibrator", "hr", 0.40, 950, "=D11*E11"],
        ],
        "total_col": None,
        "extra_summary": [
            ("Direct Cost", "=SUM(F6:F11)"),
            ("Contractor Overhead (15%)", "=F13*0.15"),
            ("Profit (10% on Direct + OH)", "=(F13+F14)*0.10"),
            ("Unit Rate excl. VAT", "=F13+F14+F15"),
            ("VAT (13%)", "=F16*0.13"),
            ("All-In Unit Rate incl. VAT", "=F16+F17"),
        ],
    },
    {
        "id": "ipc_bill",
        "title": "Interim Payment Certificate (IPC) Abstract",
        "category": "BOQ & Cost",
        "standard": "FIDIC Clause 14.3",
        "page_link": "pages/7_IPC_Running_Bill.py",
        "page_label": "Open IPC / Running Bill",
        "summary": "Running bill template calculating Previous, This Bill, and Cumulative quantities/amounts with retention and VAT.",
        "columns": ["Sl", "Item", "Unit", "BOQ Qty", "Rate (NPR)", "Previous Qty", "Cumulative Qty", "This Bill Qty", "This Bill Amount (NPR)"],
        "rows": [
            [1, "Clearing and grubbing", "m2", 5000, 38, 3000, 5000, "=G6-F6", "=H6*E6"],
            [2, "Road cutting, ordinary soil", "m3", 8000, 295, 2500, 5200, "=G7-F7", "=H7*E7"],
            [3, "Embankment fill", "m3", 12000, 610, 1200, 4800, "=G8-F8", "=H8*E8"],
            [4, "Granular subbase", "m3", 2500, 3150, 0, 1000, "=G9-F9", "=H9*E9"],
        ],
        "total_col": 9,
    },
    {
        "id": "measurement_book",
        "title": "Standard Measurement Book (MB) Sheet",
        "category": "BOQ & Cost",
        "standard": "CPWD / PWD MB Form",
        "page_link": "pages/8_Measurement_Book.py",
        "page_label": "Open Measurement Book",
        "summary": "Detailed measurement register (Nos x L x B x D) with deduction rows for openings/voids and net quantity formula.",
        "columns": ["Item", "Unit", "Location / Chainage", "Nos", "L (m)", "B (m)", "D (m)", "Deduct (Yes/No)", "Net Quantity"],
        "rows": [
            ["Foundation excavation", "m3", "CH 0+000 - 0+050", 1, 50.0, 6.0, 0.5, "No", "=D6*E6*F6*G6*IF(H6=\"Yes\",-1,1)"],
            ["Deduct existing culvert", "m3", "CH 0+025", 1, 6.0, 1.5, 0.5, "Yes", "=D7*E7*F7*G7*IF(H7=\"Yes\",-1,1)"],
            ["Stone masonry retaining wall", "m3", "CH 0+100 - 0+130", 2, 30.0, 0.6, 1.8, "No", "=D8*E8*F8*G8*IF(H8=\"Yes\",-1,1)"],
        ],
        "total_col": 9,
    },
    {
        "id": "variation_order",
        "title": "Variation Order (VO) & Financial Impact Log",
        "category": "BOQ & Cost",
        "standard": "FIDIC Clause 13",
        "page_link": "pages/9_Variation_Orders.py",
        "page_label": "Open Variation Orders",
        "summary": "Tracks proposed, approved, and rejected additions/omissions with signed net financial impact against contract value.",
        "columns": ["VO No", "Description", "Type", "Unit", "Qty", "Rate (NPR)", "Net Amount (NPR)", "Status"],
        "rows": [
            ["VO-01", "Extra rock excavation at abutment", "Addition", "m3", 500, 1380, "=E6*F6*IF(C6=\"Omission\",-1,1)", "Approved"],
            ["VO-02", "Omit 2 pipe culverts at CH 1+400", "Omission", "m", 20, 15400, "=E7*F7*IF(C7=\"Omission\",-1,1)", "Proposed"],
            ["VO-03", "Additional gabion toe protection", "Addition", "m3", 180, 4850, "=E8*F8*IF(C8=\"Omission\",-1,1)", "Approved"],
        ],
        "total_col": 7,
    },
    {
        "id": "dpr_log",
        "title": "Daily Progress Report (DPR) Site Template",
        "category": "Site Control",
        "standard": "Site Management Standard",
        "page_link": "pages/11_Daily_Progress_Report.py",
        "page_label": "Open Daily Progress Report",
        "summary": "Daily site activity log capturing planned vs achieved quantities, workforce, machinery hours, weather, and site constraints.",
        "columns": ["Activity", "Location", "Unit", "Today Qty", "Cumulative Qty", "Workers", "Equipment Hrs", "Remarks"],
        "rows": [
            ["Embankment fill", "CH 0+200 - 0+400", "m3", 320, 4200, 14, 16, "Moisture within OMC"],
            ["Granular subbase", "CH 0+000 - 0+150", "m3", 95, 810, 10, 12, "Compacted 6 passes"],
            ["Culvert wingwall RCC", "CH 0+480", "m3", 18, 54, 12, 6, "6 cubes cast"],
        ],
        "total_col": None,
    },
    {
        "id": "rfi_submittal_ncr",
        "title": "RFI, Submittal, NCR & Inspection Register",
        "category": "Site Control",
        "standard": "ISO 9001 / FIDIC",
        "page_link": "pages/15_Site_Registers.py",
        "page_label": "Open Site Registers",
        "summary": "Unified site correspondence & quality control tracker with due dates, aging days, and overdue flags.",
        "columns": ["Ref", "Type", "Subject", "Location", "Raised By", "Raised Date", "Due Date", "Status", "Remarks"],
        "rows": [
            ["RFI-001", "RFI", "Clarify culvert invert level", "CH 2+500", "Contractor", "2026-11-20", "2026-11-27", "Open", "Awaiting drawing rev"],
            ["SUB-001", "Submittal", "M25 concrete mix design", "Structures", "Contractor", "2026-11-15", "2026-11-29", "Approved", "28-day trial passed"],
            ["NCR-001", "NCR", "Low compaction at subgrade", "CH 1+200", "Engineer", "2026-11-25", "2026-12-05", "Open", "Re-roll & retest reqd"],
            ["IR-001", "Inspection Request", "Pre-pour reinforcement check", "Block A", "Contractor", "2026-12-04", "2026-12-05", "Approved", "Cover blocks verified"],
        ],
        "total_col": None,
    },
    {
        "id": "cpm_schedule",
        "title": "CPM Master Schedule & Look-Ahead Table",
        "category": "Site Control",
        "standard": "PMI / Critical Path",
        "page_link": "pages/14_CPM_Scheduler.py",
        "page_label": "Open CPM Scheduler",
        "summary": "Activity ID, duration, and finish-to-start predecessors ready to paste or import into CPM Scheduler.",
        "columns": ["ID", "Activity", "Duration (days)", "Predecessors", "Responsible", "Weight (%)"],
        "rows": [
            ["A", "Site clearing & grubbing", 10, "", "Earthwork Team", 5],
            ["B", "Earthwork cutting", 25, "A", "Earthwork Team", 15],
            ["C", "Culvert construction", 20, "A", "Structures Team", 20],
            ["D", "Embankment compaction", 30, "B", "Earthwork Team", 20],
            ["E", "Subbase & base course", 27, "C,D", "Pavement Team", 25],
            ["F", "Asphalt surfacing & road furniture", 18, "E", "Paving Crew", 15],
        ],
        "total_col": 6,
    },
    {
        "id": "eot_delay_log",
        "title": "Delay Events & EOT Claim Register",
        "category": "Site Control",
        "standard": "SCL Delay & Disruption Protocol",
        "page_link": "pages/16_Delay_EOT.py",
        "page_label": "Open Delay & EOT Calculator",
        "summary": "Chronological delay event log tracking Employer/Contractor/Neutral liability, critical path impact, and concurrency.",
        "columns": ["Event", "Start Date", "End Date", "Days", "Cause", "Critical", "Concurrent", "Notice Ref"],
        "rows": [
            ["Late handover of site section", "2026-06-01", "2026-06-20", "=C6-B6+1", "Employer", "Yes", "No", "NTC-004"],
            ["Exceptionally heavy monsoon rain", "2026-07-10", "2026-07-18", "=C7-B7+1", "Neutral", "Yes", "No", "NTC-009"],
            ["Excavator breakdown", "2026-08-05", "2026-08-12", "=C8-B8+1", "Contractor", "Yes", "No", "Internal"],
            ["Culvert design revision", "2026-08-08", "2026-08-22", "=C9-B9+1", "Employer", "Yes", "Yes", "NTC-014"],
        ],
        "total_col": 4,
    },
    {
        "id": "cube_register",
        "title": "Concrete Cube Compressive Strength Register",
        "category": "QA/QC Lab & Field",
        "standard": "IS 456:2000 / IS 516",
        "page_link": "pages/3_Concrete_Cube_QAQC.py",
        "page_label": "Open Concrete Cube QA/QC",
        "summary": "7, 14, and 28-day cube crushing test register computing cross-sectional stress (N/mm2) automatically from load (kN).",
        "columns": ["Sample", "Member", "Cast Date", "Age (days)", "Cube No", "Weight (kg)", "Load (kN)", "Size (mm)", "Strength (N/mm2)"],
        "rows": [
            ["S-01", "Slab Level 2", "2026-11-01", 7, 1, 8.40, 420, 150, "=G6*1000/(H6*H6)"],
            ["S-01", "Slab Level 2", "2026-11-01", 7, 2, 8.45, 435, 150, "=G7*1000/(H7*H7)"],
            ["S-01", "Slab Level 2", "2026-11-01", 28, 1, 8.42, 690, 150, "=G8*1000/(H8*H8)"],
            ["S-01", "Slab Level 2", "2026-11-01", 28, 2, 8.48, 705, 150, "=G9*1000/(H9*H9)"],
        ],
        "total_col": None,
    },
    {
        "id": "field_density",
        "title": "Field Density & Compaction Test Log (FDD)",
        "category": "QA/QC Lab & Field",
        "standard": "IS 2720 / ASTM D1556",
        "page_link": None,
        "page_label": "",
        "summary": "Sand replacement / core cutter compaction log comparing Dry Density against Lab MDD to compute % compaction Pass/Fail.",
        "columns": ["Test ID", "Chainage / Layer", "Lab MDD (g/cc)", "OMC (%)", "Field Wet Density", "Moisture (%)", "Dry Density (g/cc)", "Compaction (%)", "Result (Req >=95%)"],
        "rows": [
            ["FDD-01", "CH 0+200 Subgrade", 1.92, 11.5, 2.08, 11.2, "=E6/(1+F6/100)", "=G6/C6*100", "=IF(H6>=95,\"PASS\",\"FAIL\")"],
            ["FDD-02", "CH 0+350 Subgrade", 1.92, 11.5, 2.01, 12.1, "=E7/(1+F7/100)", "=G7/C7*100", "=IF(H7>=95,\"PASS\",\"FAIL\")"],
            ["FDD-03", "CH 0+500 GSB", 2.18, 7.2, 2.29, 7.0, "=E8/(1+F8/100)", "=G8/C8*100", "=IF(H8>=98,\"PASS\",\"FAIL\")"],
        ],
        "total_col": None,
    },
    {
        "id": "cement_steel_recon",
        "title": "Cement & Reinforcement Steel Reconciliation",
        "category": "QA/QC Lab & Field",
        "standard": "Audit / Store Control",
        "page_link": None,
        "page_label": "",
        "summary": "Tracks Opening Stock + Receipts - Site Issues vs Theoretical Consumption from BOQ/BBS to flag abnormal wastage.",
        "columns": ["Material", "Unit", "Opening", "Received", "Closing Stock", "Actual Issued", "Theoretical Req", "Variance", "Wastage (%)"],
        "rows": [
            ["OPC Cement (53 Grade)", "bags", 250, 1800, 310, "=C6+D6-E6", 1705, "=F6-G6", "=H6/G6*100"],
            ["TMT Rebar 16 mm", "kg", 1200, 18500, 1950, "=C7+D7-E7", 17200, "=F7-G7", "=H7/G7*100"],
            ["TMT Rebar 8 mm", "kg", 800, 6200, 640, "=C8+D8-E8", 6150, "=F8-G8", "=H8/G8*100"],
        ],
        "total_col": None,
    },
    {
        "id": "bbs_sheet",
        "title": "Bar Bending Schedule (BBS) Standard Form",
        "category": "Design & Survey",
        "standard": "IS 2502 / BS 8666",
        "page_link": "pages/4_Bar_Bending_Schedule.py",
        "page_label": "Open Bar Bending Schedule",
        "summary": "Structural steel detailing sheet (Mark, Member, Shape, Dia, Nos, A, B, C) compatible with BuildMinAI BBS Cutting Optimiser.",
        "columns": ["Mark", "Member", "Shape", "Dia (mm)", "Nos", "A (mm)", "B (mm)", "C (mm)"],
        "rows": [
            ["1", "B1 bottom main", "Straight", 16, 6, 4300, 0, 0],
            ["2", "B1 stirrups", "Stirrup", 8, 30, 180, 330, 0],
            ["3", "C1 column vertical", "L-bar", 16, 8, 3000, 400, 0],
            ["4", "Sunshade cantilever", "U-bar", 10, 20, 900, 150, 150],
            ["5", "Beam crank bar", "Crank bar", 16, 4, 4300, 300, 0],
        ],
        "total_col": None,
    },
    {
        "id": "earthwork_xsec",
        "title": "Road Cross-Section Earthwork Volume Sheet",
        "category": "Design & Survey",
        "standard": "Average End-Area Method",
        "page_link": "pages/5_Earthwork_Volume.py",
        "page_label": "Open Earthwork Volume",
        "summary": "Chainage-by-chainage cut/fill cross-section areas with Excel interval length and average end-area volume formulas.",
        "columns": ["Chainage (m)", "Cut Area (m2)", "Fill Area (m2)", "Interval (m)", "Cut Volume (m3)", "Fill Volume (m3)"],
        "rows": [
            [0, 12.4, 0.0, 0, 0, 0],
            [20, 16.8, 0.0, "=A7-A6", "=(B6+B7)/2*D7", "=(C6+C7)/2*D7"],
            [40, 8.2, 2.5, "=A8-A7", "=(B7+B8)/2*D8", "=(C7+C8)/2*D8"],
            [60, 0.0, 14.6, "=A9-A8", "=(B8+B9)/2*D9", "=(C8+C9)/2*D9"],
        ],
        "total_col": 5,
    },
    {
        "id": "material_price_tpl",
        "title": "Material Price & Market Quotation Sheet",
        "category": "Data & Procurement",
        "standard": "Procurement / Escalation",
        "page_link": "pages/18_Material_Price_Tracker.py",
        "page_label": "Open Material Price Tracker",
        "summary": "Ready-to-import quotation log for Material Price Tracker with Base Rate, Current Rate, Transport, and Landed Rate formulas.",
        "columns": ["Date", "Material", "Category", "Unit", "Location", "Supplier", "Base Rate (NPR)", "Current Rate (NPR)", "Transport (NPR)", "Landed Rate (NPR)"],
        "rows": [
            ["2026-12-01", "OPC Cement (53 Grade)", "Cement & Concrete", "bag (50 kg)", "Kathmandu", "Dealer A", 760, 810, 25, "=H6+I6"],
            ["2026-12-01", "TMT Rebar Fe500D (16 mm)", "Reinforcement & Steel", "kg", "Birgunj", "Mill B", 96, 106, 4.5, "=H7+I7"],
            ["2026-12-01", "Bitumen VG-30", "Bitumen & Fuel", "kg", "Birgunj", "Depot C", 118, 134, 6, "=H8+I8"],
        ],
        "total_col": None,
    },
    {
        "id": "equipment_hire_tpl",
        "title": "Plant & Equipment Hire Rate Comparison Sheet",
        "category": "Data & Procurement",
        "standard": "Plant Management",
        "page_link": "pages/19_Equipment_Hire_Rates.py",
        "page_label": "Open Equipment Hire Rates",
        "summary": "Vendor quotation sheet comparing Dry vs Wet hire rates, fuel burn, operator wage, and effective hourly operating cost.",
        "columns": ["Equipment", "Category", "Hire Basis", "Unit", "Base Rate (NPR)", "Fuel (L/hr)", "Fuel Price (NPR/L)", "Operator (NPR/hr)", "All-In Hourly (NPR)"],
        "rows": [
            ["Excavator 20T", "Earthmoving", "Dry", "hr", 3200, 16, 160, 350, "=E6+F6*G6+H6"],
            ["Backhoe Loader 3DX", "Earthmoving", "Wet", "hr", 2600, 0, 160, 0, "=E7"],
            ["Vibratory Roller 10T", "Compaction & Paving", "Dry", "hr", 2400, 11, 160, 300, "=E8+F8*G8+H8"],
        ],
        "total_col": None,
    },
    {
        "id": "bep_matrix",
        "title": "BIM Execution Plan (BEP) & Model Deliverable Matrix",
        "category": "BIM & Coordination",
        "standard": "ISO 19650-2",
        "page_link": None,
        "page_label": "",
        "summary": "Defines model authorship, LOD/LOI milestones, coordinate datum, and IFC exchange requirements per discipline.",
        "columns": ["Discipline", "Model Code", "Authoring Software", "Exchange Format", "Design LOD", "Construction LOD", "Milestone Due", "Lead Coordinator"],
        "rows": [
            ["Civil / Alignment", "STR-CIV-01", "Civil 3D / OpenRoads", "IFC 4.3", "LOD 300", "LOD 350", "M2", "Highway Lead"],
            ["Structural Bridges", "STR-BRG-01", "Revit / Tekla", "IFC 4", "LOD 300", "LOD 400", "M3", "Structural Lead"],
            ["Drainage & Utilities", "MEP-DRN-01", "Civil 3D", "IFC 4", "LOD 300", "LOD 350", "M2", "Hydrology Lead"],
        ],
        "total_col": None,
    },
]


def build_template_excel(template: dict[str, Any], project_meta: dict[str, str] | None = None) -> bytes:
    """Create a styled, formula-enabled multi-sheet Excel workbook for any engineering template."""
    meta = {k: (v or "").strip() or "-" for k, v in (project_meta or {}).items()}
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Template"

    navy_fill = PatternFill("solid", fgColor="13294B")
    gold_fill = PatternFill("solid", fgColor="FFD23F")
    zebra_fill = PatternFill("solid", fgColor="F5F7FA")
    total_fill = PatternFill("solid", fgColor="E6EBF2")
    thin = Side(style="thin", color="C9D3E0")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    cols = template["columns"]
    n_cols = len(cols)

    # Row 1: Title banner
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n_cols)
    c1 = ws.cell(row=1, column=1, value=f"BuildMinAI — {template['title']}")
    c1.font = Font(name="Arial", size=14, bold=True, color="FFFFFF")
    c1.fill = navy_fill
    c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 28

    # Row 2: Subtitle / Standard
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=n_cols)
    c2 = ws.cell(row=2, column=1, value=f"Category: {template['category']}  |  Standard: {template['standard']}  |  Generated: {date.today():%d %b %Y}")
    c2.font = Font(name="Arial", size=10, bold=True, color="13294B")
    c2.fill = gold_fill
    c2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[2].height = 20

    # Row 3-4: Project metadata
    proj_text = f"Project: {meta.get('Project', '-')}   |   Contract: {meta.get('Contract No.', '-')}   |   Prepared By: {meta.get('Prepared By', '-')}"
    client_text = f"Client: {meta.get('Client', '-')}   |   Contractor: {meta.get('Contractor', '-')}   |   Consultant: {meta.get('Consultant', '-')}"
    ws.merge_cells(start_row=3, start_column=1, end_row=3, end_column=n_cols)
    ws.cell(row=3, column=1, value=proj_text).font = Font(name="Arial", size=9.5, color="13294B")
    ws.merge_cells(start_row=4, start_column=1, end_row=4, end_column=n_cols)
    ws.cell(row=4, column=1, value=client_text).font = Font(name="Arial", size=9.5, color="51627C")

    # Row 5: Table Headers
    header_row = 5
    ws.row_dimensions[header_row].height = 22
    for idx, heading in enumerate(cols, start=1):
        cell = ws.cell(row=header_row, column=idx, value=heading)
        cell.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
        cell.fill = navy_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border

    # Data rows starting at row 6
    start_data_row = 6
    rows = template["rows"]
    for r_offset, row_vals in enumerate(rows):
        r_num = start_data_row + r_offset
        ws.row_dimensions[r_num].height = 19
        for c_idx, val in enumerate(row_vals, start=1):
            cell = ws.cell(row=r_num, column=c_idx, value=val)
            cell.font = Font(name="Arial", size=10, color="13294B")
            cell.border = border
            if r_offset % 2 == 1:
                cell.fill = zebra_fill
            if isinstance(val, (int, float)) or (isinstance(val, str) and val.startswith("=")):
                cell.alignment = Alignment(horizontal="right", vertical="center")
                if isinstance(val, float) or (isinstance(val, str) and "*" in val):
                    cell.number_format = "#,##0.00"
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

    last_data_row = start_data_row + len(rows) - 1
    total_col = template.get("total_col")
    if total_col:
        tot_row = last_data_row + 1
        ws.cell(row=tot_row, column=1, value="TOTAL").font = Font(name="Arial", size=10, bold=True, color="13294B")
        col_letter = get_column_letter(total_col)
        for c_idx in range(1, n_cols + 1):
            cell = ws.cell(row=tot_row, column=c_idx)
            cell.fill = total_fill
            cell.border = border
        tot_cell = ws.cell(row=tot_row, column=total_col, value=f"=SUM({col_letter}{start_data_row}:{col_letter}{last_data_row})")
        tot_cell.font = Font(name="Arial", size=10, bold=True, color="13294B")
        tot_cell.alignment = Alignment(horizontal="right", vertical="center")
        tot_cell.number_format = "#,##0.00"
        last_data_row = tot_row

    # Optional extra summary block (e.g., Rate Analysis OH/Profit/VAT)
    if template.get("extra_summary"):
        cur_row = last_data_row + 2
        for label, formula in template["extra_summary"]:
            lbl_cell = ws.cell(row=cur_row, column=max(1, n_cols - 1), value=label)
            lbl_cell.font = Font(name="Arial", size=10, bold=("All-In" in label or "Direct" in label), color="13294B")
            lbl_cell.border = border
            val_cell = ws.cell(row=cur_row, column=n_cols, value=formula)
            val_cell.font = Font(name="Arial", size=10, bold=("All-In" in label or "Direct" in label), color="13294B")
            val_cell.number_format = "#,##0.00"
            val_cell.alignment = Alignment(horizontal="right", vertical="center")
            val_cell.border = border
            if "All-In" in label:
                lbl_cell.fill = gold_fill
                val_cell.fill = gold_fill
            cur_row += 1

    # Auto column widths
    for c_idx in range(1, n_cols + 1):
        col_letter = get_column_letter(c_idx)
        max_len = len(str(cols[c_idx - 1]))
        for row_vals in rows:
            val_str = str(row_vals[c_idx - 1])
            if not val_str.startswith("="):
                max_len = max(max_len, len(val_str))
        ws.column_dimensions[col_letter].width = min(max(max_len + 5, 13), 42)
    ws.freeze_panes = "A6"

    # Second sheet: Engineering Notes & Instructions
    ws2 = wb.create_sheet("Guide & Sign-off")
    guide_rows = [
        ("Template Title", template["title"]),
        ("Discipline", template["category"]),
        ("Applicable Standard", template["standard"]),
        ("Purpose", template["summary"]),
        ("Project", meta.get("Project", "-")),
        ("Contract No.", meta.get("Contract No.", "-")),
        ("Client", meta.get("Client", "-")),
        ("Contractor", meta.get("Contractor", "-")),
        ("Consultant", meta.get("Consultant", "-")),
        ("Prepared By", meta.get("Prepared By", "-")),
        ("Checked By", ""),
        ("Approved By", ""),
        ("Note", "Verify all rates, formulas, and code clauses against your signed contract specifications."),
    ]
    for r_idx, (k, v) in enumerate(guide_rows, start=1):
        ck = ws2.cell(row=r_idx, column=1, value=k)
        ck.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
        ck.fill = navy_fill
        ck.border = border
        cv = ws2.cell(row=r_idx, column=2, value=v)
        cv.font = Font(name="Arial", size=10, color="13294B")
        cv.border = border
    ws2.column_dimensions["A"].width = 24
    ws2.column_dimensions["B"].width = 72

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def template_dataframe(template: dict[str, Any]) -> pd.DataFrame:
    """Return a clean DataFrame preview (converting Excel formulas to readable placeholders or evaluated numbers where easy)."""
    df = pd.DataFrame(template["rows"], columns=template["columns"])
    return df


def sanitize_filename(name: str) -> str:
    """Safe lowercase filename stem."""
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", name.strip()).strip("_").lower()
    return cleaned or "template"


def safe_page_link(page_path: str, label: str, icon: str | None = None, stretch: bool = False) -> None:
    """Render st.page_link when multipage registry is active, falling back gracefully otherwise."""
    import streamlit as st

    kwargs: dict[str, Any] = {"label": label}
    if icon:
        kwargs["icon"] = icon
    if stretch:
        kwargs["width"] = "stretch"
    try:
        st.page_link(page_path, **kwargs)
    except Exception:
        st.caption(f"Compatible tool: **{label}** (open from the sidebar)")
