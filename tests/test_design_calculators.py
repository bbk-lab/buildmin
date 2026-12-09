"""Unit and Streamlit AppTest suite for Module D Design Calculators and Printable PDF Shell."""
import os
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.brand import info_html, shell, sign_html, table_html  # noqa: E402
from core.design import (  # noqa: E402
    compute_seismic_base_shear,
    design_concrete_mix,
    design_rcc_beam,
    design_rcc_column,
    design_rcc_footing,
    design_rcc_slab,
    design_retaining_wall,
    tau_c_is456,
)


class TestDesignCalculations(unittest.TestCase):
    def test_tau_c_is456(self):
        # IS 456 Table 19: M20 at pt=0.50% is 0.48 N/mm2
        self.assertAlmostEqual(tau_c_is456(20, 0.50), 0.48, places=2)

    def test_rcc_beam_singly_and_doubly(self):
        singly = design_rcc_beam(5.0, 300.0, 500.0, 25.0, 25.0, 500.0, 120.0, 95.0, 16, 8, 2)
        self.assertEqual(singly["section_type"], "Singly reinforced")
        self.assertTrue(singly["shear_ok"])
        self.assertGreaterEqual(singly["ast_prov_mm2"], singly["ast_req_mm2"])

        doubly = design_rcc_beam(6.0, 250.0, 400.0, 25.0, 20.0, 500.0, 220.0, 130.0, 20, 8, 2)
        self.assertEqual(doubly["section_type"], "Doubly reinforced")
        self.assertGreater(doubly["asc_req_mm2"], 0.0)

    def test_rcc_slab_two_way_and_one_way(self):
        two_way = design_rcc_slab(4.0, 5.0, "Two adjacent edges discontinuous", 150.0, 20.0, 1.5, 3.0, 25.0, 500.0, 10)
        self.assertEqual(two_way["slab_type"], "Two-way slab")
        self.assertGreater(two_way["mx_pos_knm"], 0.0)
        self.assertGreater(two_way["my_pos_knm"], 0.0)

        one_way = design_rcc_slab(3.0, 7.5, "Four edges discontinuous (simply supported, torsion held)", 150.0, 20.0, 1.5, 3.0, 25.0, 500.0, 10)
        self.assertEqual(one_way["slab_type"], "One-way slab")
        self.assertEqual(one_way["my_pos_knm"], 0.0)

    def test_rcc_column_and_footing(self):
        col = design_rcc_column(350.0, 450.0, 3.2, 1200.0, 80.0, 25.0, 500.0, 1.6, 16, 8, 40.0)
        self.assertTrue(col["is_short"])
        self.assertTrue(col["status_ok"])
        self.assertGreater(len(col["pm_curve"]), 10)

        ft = design_rcc_footing(900.0, 30.0, 180.0, 350.0, 450.0, 550.0, 50.0, 25.0, 500.0, 12)
        self.assertTrue(ft["bearing_ok"])
        self.assertTrue(ft["one_way_ok"])
        self.assertTrue(ft["two_way_ok"])

        shallow = design_rcc_footing(900.0, 30.0, 180.0, 350.0, 450.0, 350.0, 50.0, 25.0, 500.0, 12)
        self.assertFalse(shallow["one_way_ok"])

    def test_concrete_mix_design(self):
        res = design_concrete_mix(
            fck=25, exposure="Moderate", cement_type="OPC 53 Grade", msa_mm=20,
            slump_mm=100.0, zone="Zone II", pumped=True, admix_pct=0.8, water_red_pct=18.0,
            sg_cement=3.15, sg_fa=2.65, sg_ca=2.70, sg_admix=1.12,
            fa_moisture_pct=3.5, fa_abs_pct=1.0, ca_moisture_pct=0.5, ca_abs_pct=0.5,
        )
        self.assertTrue(res["grade_ok"])
        self.assertLessEqual(res["wc_adopted"], 0.50)
        self.assertGreaterEqual(res["cement_kg"], 300.0)
        # Site sand should exceed SSD sand when moisture > absorption
        self.assertGreater(res["fa_site_kg"], res["fa_ssd_kg"])
        self.assertLess(res["water_site_kg"], res["water_ssd_kg"])

    def test_retaining_wall_cantilever_and_gravity(self):
        rw = design_retaining_wall(
            "Cantilever RCC", 4.0, 0.25, 0.45, 0.45, 0.85, 1.90,
            18.5, 32.0, 0.0, 10.0, 0.55, 220.0, 25.0,
        )
        self.assertTrue(rw["fos_ot_ok"])
        self.assertTrue(rw["fos_sl_ok"])
        self.assertTrue(rw["bearing_ok"])

        with self.assertRaises(ValueError):
            design_retaining_wall(
                "Gravity / Stone Masonry", 3.0, 0.6, 1.8, 0.0, 0.0, 0.0,
                18.5, 30.0, 32.0, 0.0, 0.50, 200.0, 22.0,
            )

    def test_seismic_base_shear_is1893_and_nbc105(self):
        stories = pd.DataFrame([
            {"Floor": "1F", "Height h_i (m)": 3.2, "Seismic Weight W_i (kN)": 2500.0},
            {"Floor": "2F", "Height h_i (m)": 6.4, "Seismic Weight W_i (kN)": 2500.0},
            {"Floor": "Roof", "Height h_i (m)": 9.6, "Seismic Weight W_i (kN)": 2000.0},
        ])
        r1 = compute_seismic_base_shear("IS 1893 (Part 1): 2016", 0.36, 1.2, 5.0, "Type II (Medium)", 0.45, stories)
        self.assertAlmostEqual(r1["stories"]["Lateral Force Q_i (kN)"].sum(), r1["base_shear_kn"], delta=0.5)
        self.assertAlmostEqual(r1["stories"].iloc[0]["Story Shear V_i (kN)"], r1["base_shear_kn"], delta=0.5)

        r2 = compute_seismic_base_shear("NBC 105:2020", 0.35, 1.0, 4.0, "Soil B (Medium)", 0.50, stories, nbc_omega=1.5)
        self.assertAlmostEqual(r2["stories"]["Lateral Force Q_i (kN)"].sum(), r2["base_shear_kn"], delta=0.5)

    def test_professional_pdf_shell(self):
        df = pd.DataFrame([{"Check": "Bearing", "Status": "Pass"}, {"Check": "Sliding", "Status": "Fail"}])
        body = info_html({"Project": "<Test & Co>"}) + table_html(df) + sign_html(["A. Engineer", "", ""])
        doc = shell("Design Report", body)
        self.assertIn("bm-sheet", doc)
        self.assertIn("print-color-adjust:exact", doc)
        self.assertIn("&lt;Test &amp; Co&gt;", doc)
        self.assertIn('<span class="bm-b ok">Pass</span>', doc)
        self.assertIn('<span class="bm-b bad">Fail</span>', doc)


class TestDesignAndExistingPages(unittest.TestCase):
    def _run(self, rel_path: str):
        from streamlit.testing.v1 import AppTest

        old = os.getcwd()
        os.chdir(ROOT)
        try:
            at = AppTest.from_file(str(ROOT / rel_path), default_timeout=25)
            at.run()
            self.assertFalse(at.exception, f"Exceptions on {rel_path}: {at.exception}")
            return at
        finally:
            os.chdir(old)

    def test_new_design_pages_and_navigation(self):
        from streamlit.testing.v1 import AppTest

        for rel in (
            "pages/21_RCC_Structural_Design.py",
            "pages/22_Concrete_Mix_Design.py",
            "pages/23_Retaining_Wall.py",
            "pages/24_Seismic_Base_Shear.py",
        ):
            self._run(rel)

        old = os.getcwd()
        os.chdir(ROOT)
        try:
            for rel in (
                "pages/21_RCC_Structural_Design.py",
                "pages/22_Concrete_Mix_Design.py",
                "pages/23_Retaining_Wall.py",
                "pages/24_Seismic_Base_Shear.py",
            ):
                at = AppTest.from_file(str(ROOT / "Home.py"), default_timeout=25)
                at.run()
                at.switch_page(rel).run()
                self.assertFalse(at.exception, f"Navigation failed for {rel}: {at.exception}")
        finally:
            os.chdir(old)

    def test_existing_pages_regression(self):
        for rel in (
            "Home.py",
            "pages/2_Rate_Analysis.py",
            "pages/3_Concrete_Cube_QAQC.py",
            "pages/4_Bar_Bending_Schedule.py",
            "pages/12_Culvert_Hydraulics.py",
        ):
            self._run(rel)


if __name__ == "__main__":
    unittest.main(verbosity=2)
