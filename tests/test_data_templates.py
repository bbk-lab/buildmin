"""Unit and Streamlit AppTest integration tests for Module H and Dashboard."""
import io
import os
import sys
import unittest
from pathlib import Path

import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.data_templates import (  # noqa: E402
    TEMPLATE_CATALOG,
    bar_comparison_svg,
    build_template_excel,
    compute_equipment_rates,
    compute_fleet_deployment,
    compute_material_impact,
    compute_material_prices,
    default_equipment_rates,
    default_material_history,
    default_material_prices,
    sanitize_filename,
    trend_line_svg,
)


class TestDataTemplatesCore(unittest.TestCase):
    def test_material_prices_computation_and_alerts(self):
        df = pd.DataFrame([
            {"Material": "Cement", "Base Rate (NPR)": 700.0, "Current Rate (NPR)": 840.0, "Transport (NPR)": 20.0, "Alert Threshold (%)": 10.0},
            {"Material": "Bricks", "Base Rate (NPR)": 1000.0, "Current Rate (NPR)": 900.0, "Transport (NPR)": 100.0, "Alert Threshold (%)": 10.0},
            {"Material": "Sand", "Base Rate (NPR)": 2000.0, "Current Rate (NPR)": 2050.0, "Transport (NPR)": 300.0, "Alert Threshold (%)": 10.0},
            {"Material": "ZeroBase", "Base Rate (NPR)": 0.0, "Current Rate (NPR)": 100.0, "Transport (NPR)": 0.0, "Alert Threshold (%)": 10.0},
        ])
        out = compute_material_prices(df)
        self.assertEqual(len(out), 4)
        self.assertAlmostEqual(out.loc[0, "Landed Rate (NPR)"], 860.0)
        self.assertAlmostEqual(out.loc[0, "Variance (%)"], 20.0)
        self.assertEqual(out.loc[0, "Status"], "Spike Alert")
        self.assertEqual(out.loc[1, "Status"], "Price Drop")
        self.assertEqual(out.loc[2, "Status"], "Normal")
        self.assertEqual(out.loc[3, "Variance (%)"], 0.0)

    def test_material_defaults_and_impact(self):
        prices = compute_material_prices(default_material_prices())
        self.assertGreaterEqual(len(prices), 10)
        hist = default_material_history()
        self.assertGreater(len(hist), 10)

        basket = pd.DataFrame([
            {"Material": prices.loc[0, "Material"], "Quantity": 100.0},
        ])
        impact = compute_material_impact(prices, basket)
        self.assertEqual(len(impact), 1)
        expected_base = 100.0 * prices.loc[0, "Base Rate (NPR)"]
        expected_curr = 100.0 * prices.loc[0, "Landed Rate (NPR)"]
        self.assertAlmostEqual(impact.loc[0, "Base Cost (NPR)"], expected_base)
        self.assertAlmostEqual(impact.loc[0, "Current Landed Cost (NPR)"], expected_curr)
        self.assertAlmostEqual(impact.loc[0, "Cost Escalation (NPR)"], expected_curr - expected_base)

    def test_equipment_rates_and_fleet(self):
        df = pd.DataFrame([
            {"Equipment": "Excavator", "Hire Basis": "Dry", "Unit": "hr", "Base Rate (NPR)": 3000.0, "Fuel (L/hr)": 15.0, "Fuel Price (NPR/L)": 160.0, "Operator (NPR/hr)": 300.0, "Maint (%)": 10.0, "Mobilization (NPR)": 20000.0, "Output (unit/hr)": 50.0},
            {"Equipment": "Roller", "Hire Basis": "Wet", "Unit": "day", "Base Rate (NPR)": 24000.0, "Fuel (L/hr)": 10.0, "Fuel Price (NPR/L)": 160.0, "Operator (NPR/hr)": 300.0, "Maint (%)": 10.0, "Mobilization (NPR)": 10000.0, "Output (unit/hr)": 0.0},
            {"Equipment": "Crane", "Hire Basis": "Wet", "Unit": "month", "Base Rate (NPR)": 400000.0, "Fuel (L/hr)": 0.0, "Fuel Price (NPR/L)": 160.0, "Operator (NPR/hr)": 0.0, "Maint (%)": 0.0, "Mobilization (NPR)": 30000.0, "Output (unit/hr)": 1.0},
        ])
        rates = compute_equipment_rates(df, hrs_per_day=8.0, hrs_per_month=200.0)
        # Dry excavator: 3000 + 15*160 (2400) + 300 + 300 = 6000
        self.assertAlmostEqual(rates.loc[0, "All-In Hourly (NPR)"], 6000.0)
        self.assertAlmostEqual(rates.loc[0, "Unit Work Cost (NPR/unit)"], 120.0)
        # Wet roller: 24000 / 8 = 3000, ignores fuel/op/maint; 0 output -> 0 unit work cost
        self.assertAlmostEqual(rates.loc[1, "All-In Hourly (NPR)"], 3000.0)
        self.assertAlmostEqual(rates.loc[1, "Unit Work Cost (NPR/unit)"], 0.0)
        # Wet crane: 400000 / 200 = 2000
        self.assertAlmostEqual(rates.loc[2, "All-In Hourly (NPR)"], 2000.0)

        fleet = pd.DataFrame([{"Equipment": "Excavator", "Nos": 2, "Working Hrs/Unit": 100.0, "Idle Hrs/Unit": 10.0, "Mob Trips": 1}])
        dep = compute_fleet_deployment(rates, fleet, standby_pct=50.0)
        self.assertAlmostEqual(dep.loc[0, "Working Cost (NPR)"], 200.0 * 6000.0)
        self.assertAlmostEqual(dep.loc[0, "Standby Cost (NPR)"], 20.0 * 3000.0 * 0.5)
        self.assertAlmostEqual(dep.loc[0, "Mob Cost (NPR)"], 20000.0)

        defaults = compute_equipment_rates(default_equipment_rates())
        self.assertGreaterEqual(len(defaults), 10)

    def test_template_catalog_and_excel_generation(self):
        ids = set()
        for tpl in TEMPLATE_CATALOG:
            self.assertNotIn(tpl["id"], ids)
            ids.add(tpl["id"])
            self.assertGreater(len(tpl["columns"]), 2)
            for row in tpl["rows"]:
                self.assertEqual(len(row), len(tpl["columns"]), f"Row width mismatch in {tpl['id']}")
            if tpl.get("page_link"):
                self.assertTrue((ROOT / tpl["page_link"]).exists(), f"Missing linked page {tpl['page_link']}")

            raw = build_template_excel(tpl, {"Project": "Test Highway", "Contract No.": "C-101"})
            wb = openpyxl.load_workbook(io.BytesIO(raw), data_only=False)
            self.assertEqual(wb.sheetnames, ["Template", "Guide & Sign-off"])
            ws = wb["Template"]
            self.assertIn(tpl["title"], str(ws["A1"].value))
            self.assertIn("Test Highway", str(ws["A3"].value))

    def test_svg_xss_escaping(self):
        svg1 = bar_comparison_svg(["<script>alert(1)</script>"], [12.5], title="<img src=x>", unit="%")
        self.assertNotIn("<script>", svg1)
        self.assertIn("&lt;script&gt;", svg1)
        svg2 = trend_line_svg(["Jan 26", "Feb 26"], {"<b>Item</b>": [(0, 100.0), (1, 120.0)]})
        self.assertNotIn("<b>Item</b>", svg2)
        self.assertIn("&lt;b&gt;Item&lt;/b&gt;", svg2)
        self.assertEqual(sanitize_filename("BOQ & Cost!"), "boq_cost")


class TestStreamlitPages(unittest.TestCase):
    def _run_page(self, rel_path: str):
        from streamlit.testing.v1 import AppTest

        old_cwd = os.getcwd()
        os.chdir(ROOT)
        try:
            at = AppTest.from_file(str(ROOT / rel_path), default_timeout=20)
            at.run()
            self.assertFalse(at.exception, f"Exceptions on {rel_path}: {at.exception}")
            return at
        finally:
            os.chdir(old_cwd)

    def test_home_dashboard(self):
        at = self._run_page("Home.py")
        self.assertTrue(len(at.dataframe) >= 1)

    def test_material_price_tracker_page(self):
        at = self._run_page("pages/18_Material_Price_Tracker.py")
        self.assertTrue(len(at.metric) >= 4)

    def test_equipment_hire_rates_page(self):
        at = self._run_page("pages/19_Equipment_Hire_Rates.py")
        self.assertTrue(len(at.metric) >= 4)

    def test_template_store_page(self):
        at = self._run_page("pages/20_Template_Store.py")
        self.assertTrue(len(at.metric) >= 3)

    def test_multipage_navigation_from_home(self):
        from streamlit.testing.v1 import AppTest

        old_cwd = os.getcwd()
        os.chdir(ROOT)
        try:
            for target in (
                "pages/18_Material_Price_Tracker.py",
                "pages/19_Equipment_Hire_Rates.py",
                "pages/20_Template_Store.py",
            ):
                at = AppTest.from_file(str(ROOT / "Home.py"), default_timeout=20)
                at.run()
                at.switch_page(target).run()
                self.assertFalse(at.exception, f"Exceptions navigating to {target}: {at.exception}")
        finally:
            os.chdir(old_cwd)


if __name__ == "__main__":
    unittest.main(verbosity=2)
