"""Pure-Python engineering design calculations and SVG technical diagrams for Module D."""
from __future__ import annotations

import html
import math
from typing import Any

import pandas as pd

NAVY = "#13294B"
GOLD = "#FFD23F"
GREEN = "#126B52"
RED = "#9C2118"
SLATE = "#51627C"
BORDER = "#C9D3E0"


# ==============================================================================
# 1. RCC STRUCTURAL DESIGN (IS 456:2000 LIMIT STATE METHOD)
# ==============================================================================

XU_MAX_RATIO = {415: 0.48, 500: 0.46, 550: 0.44}

TAU_C_MAX = {15: 2.5, 20: 2.8, 25: 3.1, 30: 3.5, 35: 3.7, 40: 4.0, 45: 4.0, 50: 4.0}

# IS 456 Table 26 two-way slab bending moment coefficients:
# (alpha_x_neg, alpha_x_pos, alpha_y_neg, alpha_y_pos) across r = ly/lx in [1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.75, 2.0]
SLAB_RATIOS = [1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.75, 2.0]
SLAB_TABLE_26: dict[str, dict[str, list[float]]] = {
    "Interior panel (all 4 edges continuous)": {
        "x_neg": [0.032, 0.037, 0.043, 0.047, 0.051, 0.053, 0.060, 0.065],
        "x_pos": [0.024, 0.028, 0.032, 0.036, 0.039, 0.041, 0.045, 0.049],
        "y_neg": [0.032] * 8,
        "y_pos": [0.024] * 8,
    },
    "One short edge discontinuous": {
        "x_neg": [0.037, 0.043, 0.048, 0.051, 0.055, 0.057, 0.064, 0.068],
        "x_pos": [0.028, 0.032, 0.036, 0.039, 0.041, 0.044, 0.048, 0.052],
        "y_neg": [0.037] * 8,
        "y_pos": [0.028] * 8,
    },
    "One long edge discontinuous": {
        "x_neg": [0.037, 0.044, 0.052, 0.057, 0.063, 0.067, 0.077, 0.085],
        "x_pos": [0.028, 0.033, 0.039, 0.044, 0.047, 0.051, 0.059, 0.065],
        "y_neg": [0.037] * 8,
        "y_pos": [0.028] * 8,
    },
    "Two adjacent edges discontinuous": {
        "x_neg": [0.047, 0.053, 0.060, 0.065, 0.071, 0.075, 0.084, 0.091],
        "x_pos": [0.035, 0.040, 0.045, 0.049, 0.053, 0.056, 0.063, 0.069],
        "y_neg": [0.047] * 8,
        "y_pos": [0.035] * 8,
    },
    "Two short edges discontinuous": {
        "x_neg": [0.045, 0.049, 0.052, 0.056, 0.059, 0.060, 0.065, 0.069],
        "x_pos": [0.035, 0.037, 0.040, 0.043, 0.044, 0.045, 0.049, 0.052],
        "y_neg": [0.0] * 8,
        "y_pos": [0.035] * 8,
    },
    "Two long edges discontinuous": {
        "x_neg": [0.0] * 8,
        "x_pos": [0.035, 0.043, 0.051, 0.057, 0.063, 0.068, 0.080, 0.088],
        "y_neg": [0.045] * 8,
        "y_pos": [0.035] * 8,
    },
    "Three edges discontinuous (one long continuous)": {
        "x_neg": [0.057, 0.064, 0.071, 0.076, 0.080, 0.084, 0.091, 0.097],
        "x_pos": [0.043, 0.048, 0.053, 0.057, 0.060, 0.064, 0.069, 0.073],
        "y_neg": [0.0] * 8,
        "y_pos": [0.043] * 8,
    },
    "Three edges discontinuous (one short continuous)": {
        "x_neg": [0.0] * 8,
        "x_pos": [0.043, 0.051, 0.059, 0.065, 0.071, 0.076, 0.087, 0.096],
        "y_neg": [0.057] * 8,
        "y_pos": [0.043] * 8,
    },
    "Four edges discontinuous (simply supported, torsion held)": {
        "x_neg": [0.0] * 8,
        "x_pos": [0.056, 0.064, 0.072, 0.079, 0.085, 0.089, 0.100, 0.107],
        "y_neg": [0.0] * 8,
        "y_pos": [0.056] * 8,
    },
}


def _interp_list(x: float, xs: list[float], ys: list[float]) -> float:
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            t = (x - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] + t * (ys[i + 1] - ys[i])
    return ys[-1]


def tau_c_is456(fck: float, pt_pct: float) -> float:
    """Design shear strength of concrete tau_c (N/mm2) per IS 456 Table 19 / SP 16."""
    pt = min(max(float(pt_pct), 0.15), 3.0)
    beta = max((0.8 * fck) / (6.89 * pt), 1.0)
    return round(0.85 * math.sqrt(0.8 * fck) * (math.sqrt(1.0 + 5.0 * beta) - 1.0) / (6.0 * beta), 3)


def tau_c_max_is456(fck: float) -> float:
    """Maximum shear stress tau_c,max (N/mm2) per IS 456 Table 20."""
    keys = sorted(TAU_C_MAX)
    for k in keys:
        if fck <= k:
            return TAU_C_MAX[k]
    return 4.0


def design_rcc_beam(
    span_m: float,
    b_mm: float,
    D_mm: float,
    cover_mm: float,
    fck: float,
    fy: float,
    mu_knm: float,
    vu_kn: float,
    main_dia: int = 16,
    stirrup_dia: int = 8,
    stirrup_legs: int = 2,
) -> dict[str, Any]:
    """Limit state design of rectangular RCC beam (IS 456:2000)."""
    d = D_mm - cover_mm - stirrup_dia - main_dia / 2.0
    if d <= 50:
        raise ValueError("Effective depth d is too small. Increase overall depth D or reduce cover.")
    d_prime = cover_mm + stirrup_dia + main_dia / 2.0
    xu_d = XU_MAX_RATIO.get(int(fy), 0.46)
    k_lim = 0.36 * xu_d * (1.0 - 0.42 * xu_d)
    mu_lim_knm = k_lim * fck * b_mm * (d ** 2) / 1e6

    mu_nmm = mu_knm * 1e6
    ast_min = 0.85 * b_mm * d / fy
    ast_max = 0.04 * b_mm * D_mm

    if mu_knm <= mu_lim_knm:
        section_type = "Singly reinforced"
        radicand = max(0.0, 1.0 - (4.6 * mu_nmm) / (fck * b_mm * d ** 2))
        ast_req = 0.5 * (fck / fy) * (1.0 - math.sqrt(radicand)) * b_mm * d
        asc_req = 0.0
    else:
        section_type = "Doubly reinforced"
        ast1 = (0.36 * fck * b_mm * xu_d * d) / (0.87 * fy)
        mu2_nmm = (mu_knm - mu_lim_knm) * 1e6
        # Design compression steel stress approx (IS 456 / SP 16 strain compatibility)
        eps_sc = 0.0035 * (1.0 - d_prime / (xu_d * d))
        fsc = min(0.87 * fy, max(0.0, eps_sc * 200000.0))
        if fsc <= 0:
            raise ValueError("Beam depth is too small for doubly reinforced compression steel.")
        asc_req = mu2_nmm / (fsc * (d - d_prime))
        ast2 = mu2_nmm / (0.87 * fy * (d - d_prime))
        ast_req = ast1 + ast2

    ast_des = max(ast_req, ast_min)
    bar_area = math.pi * (main_dia ** 2) / 4.0
    n_main = max(2, math.ceil(ast_des / bar_area))
    ast_prov = n_main * bar_area
    n_comp = max(2, math.ceil(asc_req / bar_area)) if asc_req > 0 else 2
    asc_prov = n_comp * bar_area if asc_req > 0 else 0.0

    # Shear check (IS 456 Cl. 40)
    pt_pct = 100.0 * ast_prov / (b_mm * d)
    tau_v = (vu_kn * 1000.0) / (b_mm * d)
    tau_c = tau_c_is456(fck, pt_pct)
    tau_c_max = tau_c_max_is456(fck)
    shear_section_ok = tau_v <= tau_c_max

    asv = stirrup_legs * math.pi * (stirrup_dia ** 2) / 4.0
    sv_max = min(0.75 * d, 300.0)
    sv_min_steel = (0.87 * fy * asv) / (0.4 * b_mm)
    if tau_v > tau_c:
        vus_n = (tau_v - tau_c) * b_mm * d
        sv_calc = (0.87 * fy * asv * d) / vus_n
        sv_prov = min(sv_calc, sv_max, sv_min_steel)
    else:
        vus_n = 0.0
        sv_prov = min(sv_max, sv_min_steel)
    sv_prov = max(50.0, math.floor(sv_prov / 10.0) * 10.0)

    # Clear horizontal spacing between bars
    clear_spacing = (b_mm - 2 * cover_mm - 2 * stirrup_dia - n_main * main_dia) / max(n_main - 1, 1)
    ld_actual = (span_m * 1000.0) / d

    return {
        "section_type": section_type,
        "d_mm": round(d, 1),
        "mu_lim_knm": round(mu_lim_knm, 2),
        "ast_req_mm2": round(ast_req, 1),
        "ast_min_mm2": round(ast_min, 1),
        "ast_max_mm2": round(ast_max, 1),
        "ast_prov_mm2": round(ast_prov, 1),
        "n_main": n_main,
        "main_dia": main_dia,
        "asc_req_mm2": round(asc_req, 1),
        "n_comp": n_comp,
        "pt_pct": round(pt_pct, 3),
        "tau_v": round(tau_v, 3),
        "tau_c": round(tau_c, 3),
        "tau_c_max": round(tau_c_max, 3),
        "shear_ok": shear_section_ok,
        "vus_kn": round(vus_n / 1000.0, 2),
        "stirrup_dia": stirrup_dia,
        "stirrup_legs": stirrup_legs,
        "sv_prov_mm": int(sv_prov),
        "clear_spacing_mm": round(clear_spacing, 1),
        "ld_actual": round(ld_actual, 2),
        "steel_within_max": ast_prov <= ast_max,
    }


def design_rcc_slab(
    lx_m: float,
    ly_m: float,
    edge_case: str,
    D_mm: float,
    cover_mm: float,
    finish_kpa: float,
    live_kpa: float,
    fck: float,
    fy: float,
    bar_dia: int = 10,
) -> dict[str, Any]:
    """One-way / Two-way RCC slab design per IS 456:2000."""
    short_m = min(lx_m, ly_m)
    long_m = max(lx_m, ly_m)
    ratio = long_m / short_m
    is_two_way = ratio <= 2.0

    d_short = D_mm - cover_mm - bar_dia / 2.0
    d_long = d_short - bar_dia
    if d_long <= 30:
        raise ValueError("Slab thickness is too small for cover and bar size.")

    self_wt = 25.0 * (D_mm / 1000.0)
    total_service = self_wt + finish_kpa + live_kpa
    wu = 1.5 * total_service

    if is_two_way:
        tbl = SLAB_TABLE_26[edge_case]
        ax_neg = _interp_list(ratio, SLAB_RATIOS, tbl["x_neg"])
        ax_pos = _interp_list(ratio, SLAB_RATIOS, tbl["x_pos"])
        ay_neg = _interp_list(ratio, SLAB_RATIOS, tbl["y_neg"])
        ay_pos = _interp_list(ratio, SLAB_RATIOS, tbl["y_pos"])
        mx_pos = ax_pos * wu * short_m ** 2
        mx_neg = ax_neg * wu * short_m ** 2
        my_pos = ay_pos * wu * short_m ** 2
        my_neg = ay_neg * wu * short_m ** 2
    else:
        mx_pos = wu * (short_m ** 2) / 8.0
        mx_neg = 0.0 if "simply" in edge_case.lower() else wu * (short_m ** 2) / 10.0
        my_pos = 0.0
        my_neg = 0.0

    def _ast_per_m(mu_knm: float, d_eff: float) -> float:
        if mu_knm <= 0:
            return 0.0
        val = 1.0 - (4.6 * mu_knm * 1e6) / (fck * 1000.0 * d_eff ** 2)
        if val <= 0:
            raise ValueError("Slab depth inadequate for bending moment. Increase slab thickness D.")
        return 0.5 * (fck / fy) * (1.0 - math.sqrt(val)) * 1000.0 * d_eff

    ast_min = (0.0012 if fy >= 415 else 0.0015) * 1000.0 * D_mm
    ast_x = max(_ast_per_m(max(mx_pos, mx_neg), d_short), ast_min)
    ast_y = max(_ast_per_m(max(my_pos, my_neg), d_long), ast_min)

    bar_area = math.pi * (bar_dia ** 2) / 4.0
    max_sp_main = min(3.0 * d_short, 300.0)
    max_sp_dist = min(5.0 * d_short, 450.0) if not is_two_way else min(3.0 * d_long, 300.0)
    sx = max(75.0, min(math.floor((1000.0 * bar_area / ast_x) / 10.0) * 10.0, max_sp_main))
    sy = max(75.0, min(math.floor((1000.0 * bar_area / ast_y) / 10.0) * 10.0, max_sp_dist))

    ld_ratio = (short_m * 1000.0) / d_short
    basic_ld = 20.0 if "simply" in edge_case.lower() else 26.0
    # Conservative check with typical 1.3-1.5 tension modification factor
    ld_limit_est = basic_ld * 1.35

    return {
        "slab_type": "Two-way slab" if is_two_way else "One-way slab",
        "ratio": round(ratio, 2),
        "wu_kpa": round(wu, 2),
        "d_short_mm": round(d_short, 1),
        "d_long_mm": round(d_long, 1),
        "mx_pos_knm": round(mx_pos, 2),
        "mx_neg_knm": round(mx_neg, 2),
        "my_pos_knm": round(my_pos, 2),
        "my_neg_knm": round(my_neg, 2),
        "ast_min_mm2": round(ast_min, 1),
        "ast_x_mm2": round(ast_x, 1),
        "ast_y_mm2": round(ast_y, 1),
        "bar_dia": bar_dia,
        "spacing_x_mm": int(sx),
        "spacing_y_mm": int(sy),
        "ld_actual": round(ld_ratio, 2),
        "ld_limit_est": round(ld_limit_est, 1),
        "deflection_ok": ld_ratio <= ld_limit_est,
    }


def _steel_stress_is456(strain: float, fy: float) -> float:
    """Approximate IS 456 design stress (N/mm2) for deformed bars (positive=compression, negative=tension)."""
    sign = 1.0 if strain >= 0 else -1.0
    eps = abs(strain)
    fyd = 0.87 * fy
    es = 200000.0
    # Linear up to 0.8 * fyd / Es, then smooth ramp to fyd at 0.002 + fyd/Es
    e1 = 0.8 * fyd / es
    e2 = 0.002 + fyd / es
    if eps <= e1:
        stress = eps * es
    elif eps >= e2:
        stress = fyd
    else:
        stress = 0.8 * fyd + 0.2 * fyd * ((eps - e1) / (e2 - e1))
    return sign * stress


def design_rcc_column(
    b_mm: float,
    D_mm: float,
    leff_m: float,
    pu_kn: float,
    mu_knm: float,
    fck: float,
    fy: float,
    steel_pct: float = 1.5,
    bar_dia: int = 16,
    tie_dia: int = 8,
    cover_mm: float = 40.0,
) -> dict[str, Any]:
    """Short RCC column axial + uniaxial bending check per IS 456 Cl. 39."""
    ag = b_mm * D_mm
    slend_b = (leff_m * 1000.0) / b_mm
    slend_d = (leff_m * 1000.0) / D_mm
    is_short = max(slend_b, slend_d) < 12.0

    emin_mm = max((leff_m * 1000.0) / 500.0 + D_mm / 30.0, 20.0)
    mu_min_knm = pu_kn * emin_mm / 1000.0
    mu_design_knm = max(mu_knm, mu_min_knm)

    asc_req_pct = max(0.8, min(float(steel_pct), 4.0))
    asc_target = (asc_req_pct / 100.0) * ag
    bar_area = math.pi * (bar_dia ** 2) / 4.0
    n_bars = max(4, math.ceil(asc_target / bar_area))
    if n_bars % 2 == 1:
        n_bars += 1
    asc_prov = n_bars * bar_area
    pt_prov = 100.0 * asc_prov / ag
    ac = ag - asc_prov

    # Pure axial capacity (IS 456 Cl. 39.3 when e <= 0.05 D)
    pu_axial_kn = (0.4 * fck * ac + 0.67 * fy * asc_prov) / 1000.0
    puz_kn = (0.45 * fck * ac + 0.75 * fy * asc_prov) / 1000.0

    # Strain-compatibility P-M capacity at design eccentricity e = Mu / Pu
    d_prime = cover_mm + tie_dia + bar_dia / 2.0
    # Split bars symmetrically between two outer faces for conservative uniaxial check
    as_face = asc_prov / 2.0
    pm_points: list[tuple[float, float]] = [(0.0, puz_kn)]
    # Sweep xu from 0.05 D to 2.5 D
    for step in range(45):
        xu = D_mm * (0.05 + 2.45 * step / 44.0)
        if xu <= D_mm:
            # Concrete stress block IS 456 Cl. 38.1 (approx rectangular 0.36 fck * xu at 0.42 xu)
            c_conc = 0.36 * fck * b_mm * xu
            x_bar_c = 0.42 * xu
        else:
            # Section wholly in compression: Cl. 39.1(b) extreme fiber strain 0.0035 - 0.75*eps_min
            c_conc = 0.447 * fck * b_mm * D_mm
            x_bar_c = 0.5 * D_mm
        eps_top = 0.0035 * (xu - d_prime) / xu
        eps_bot = 0.0035 * (xu - (D_mm - d_prime)) / xu
        fs_top = _steel_stress_is456(eps_top, fy)
        fs_bot = _steel_stress_is456(eps_bot, fy)
        # Subtract displaced concrete if in compression
        fc_top = 0.447 * fck if eps_top > 0 else 0.0
        fc_bot = 0.447 * fck if eps_bot > 0 else 0.0
        f_top = as_face * (fs_top - fc_top)
        f_bot = as_face * (fs_bot - fc_bot)
        p_n = c_conc + f_top + f_bot
        m_nmm = c_conc * (0.5 * D_mm - x_bar_c) + f_top * (0.5 * D_mm - d_prime) - f_bot * (0.5 * D_mm - d_prime)
        pm_points.append((max(0.0, m_nmm / 1e6), max(0.0, p_n / 1000.0)))

    # Interpolate Mu capacity at Pu (or check if Pu <= Puz and inside envelope)
    mu_cap_knm = 0.0
    if pu_kn <= puz_kn:
        # Sort by descending P
        pts_desc = sorted(pm_points, key=lambda t: -t[1])
        for (m1, p1), (m2, p2) in zip(pts_desc, pts_desc[1:]):
            if p1 >= pu_kn >= p2 and abs(p1 - p2) > 1e-6:
                t = (p1 - pu_kn) / (p1 - p2)
                mu_cap_knm = max(mu_cap_knm, m1 + t * (m2 - m1))
        # Also if Pu <= min P in sweep, take max M
        if pu_kn < pts_desc[-1][1]:
            mu_cap_knm = max(m for m, _ in pm_points)

    ecc_ok = mu_design_knm <= mu_cap_knm and pu_kn <= puz_kn
    tie_spacing = min(b_mm, D_mm, 16.0 * bar_dia, 300.0)

    return {
        "is_short": is_short,
        "slenderness_max": round(max(slend_b, slend_d), 2),
        "emin_mm": round(emin_mm, 1),
        "mu_design_knm": round(mu_design_knm, 2),
        "n_bars": n_bars,
        "bar_dia": bar_dia,
        "asc_prov_mm2": round(asc_prov, 1),
        "pt_prov_pct": round(pt_prov, 2),
        "pu_axial_kn": round(pu_axial_kn, 1),
        "puz_kn": round(puz_kn, 1),
        "mu_cap_knm": round(mu_cap_knm, 2),
        "tie_dia": tie_dia,
        "tie_spacing_mm": int(math.floor(tie_spacing / 10.0) * 10),
        "status_ok": is_short and ecc_ok,
        "pm_curve": pm_points,
    }


def design_rcc_footing(
    p_service_kn: float,
    m_service_knm: float,
    sbc_kpa: float,
    cx_mm: float,
    cy_mm: float,
    D_mm: float,
    cover_mm: float,
    fck: float,
    fy: float,
    bar_dia: int = 12,
) -> dict[str, Any]:
    """Isolated pad footing design per IS 456 Cl. 34."""
    d_eff = D_mm - cover_mm - bar_dia
    if d_eff <= 100:
        raise ValueError("Footing depth D is too small. Increase thickness (typically >= 300 mm).")

    # 10% self-weight allowance for sizing
    req_area = (1.10 * p_service_kn) / sbc_kpa
    if m_service_knm > 0:
        req_area *= 1.15
    side = math.ceil(math.sqrt(req_area) * 10.0) / 10.0  # round up to 0.1 m
    B_m = max(side, cx_mm / 1000.0 + 0.4)
    L_m = max(side, cy_mm / 1000.0 + 0.4)
    area = B_m * L_m

    # Service bearing pressure check (including actual concrete self-weight or net check)
    q_avg = p_service_kn / area
    z_sec = B_m * (L_m ** 2) / 6.0
    q_max = q_avg + m_service_knm / z_sec
    q_min = q_avg - m_service_knm / z_sec
    bearing_ok = q_max <= sbc_kpa and q_min >= 0.0

    # Factored upward soil pressure for structural design
    pu_kn = 1.5 * p_service_kn
    mu_foot_knm = 1.5 * m_service_knm
    qu_max = (pu_kn / area) + (mu_foot_knm / z_sec)

    # Cantilever projection from column face
    proj_x = max(0.0, (L_m - cx_mm / 1000.0) / 2.0)
    proj_y = max(0.0, (B_m - cy_mm / 1000.0) / 2.0)

    # Bending moment per metre width at face of column
    mu_x = qu_max * (proj_x ** 2) / 2.0
    mu_y = qu_max * (proj_y ** 2) / 2.0

    def _ast_per_m(mu_val: float) -> float:
        if mu_val <= 0:
            return 0.0
        arg = 1.0 - (4.6 * mu_val * 1e6) / (fck * 1000.0 * d_eff ** 2)
        if arg <= 0:
            raise ValueError("Footing depth inadequate for flexure. Increase depth D.")
        return 0.5 * (fck / fy) * (1.0 - math.sqrt(arg)) * 1000.0 * d_eff

    ast_min = 0.0012 * 1000.0 * D_mm
    ast_x = max(_ast_per_m(mu_x), ast_min)
    ast_y = max(_ast_per_m(mu_y), ast_min)
    bar_area = math.pi * (bar_dia ** 2) / 4.0
    sx = max(75.0, min(math.floor((1000.0 * bar_area / ast_x) / 10.0) * 10.0, 300.0))
    sy = max(75.0, min(math.floor((1000.0 * bar_area / ast_y) / 10.0) * 10.0, 300.0))

    # One-way shear at d from column face
    d_m = d_eff / 1000.0
    shear_proj = max(proj_x, proj_y) - d_m
    vu1_kn_per_m = qu_max * max(0.0, shear_proj)
    tau_v1 = (vu1_kn_per_m * 1000.0) / (1000.0 * d_eff)
    pt_prov = 100.0 * ((1000.0 / sx) * bar_area) / (1000.0 * d_eff)
    tau_c = tau_c_is456(fck, pt_prov)
    one_way_ok = tau_v1 <= tau_c

    # Two-way (punching) shear at d/2 around column
    bo_mm = 2.0 * ((cx_mm + d_eff) + (cy_mm + d_eff))
    punch_area_m2 = ((cx_mm + d_eff) / 1000.0) * ((cy_mm + d_eff) / 1000.0)
    vu2_kn = max(0.0, pu_kn - (pu_kn / area) * punch_area_m2)
    tau_v2 = (vu2_kn * 1000.0) / (bo_mm * d_eff)
    beta_c = min(cx_mm, cy_mm) / max(cx_mm, cy_mm)
    ks = min(1.0, 0.5 + beta_c)
    tau_c_punch = ks * 0.25 * math.sqrt(fck)
    two_way_ok = tau_v2 <= tau_c_punch

    return {
        "B_m": round(B_m, 2),
        "L_m": round(L_m, 2),
        "area_m2": round(area, 2),
        "d_eff_mm": round(d_eff, 1),
        "q_max_kpa": round(q_max, 2),
        "q_min_kpa": round(q_min, 2),
        "bearing_ok": bearing_ok,
        "mu_x_knm": round(mu_x, 2),
        "mu_y_knm": round(mu_y, 2),
        "ast_x_mm2": round(ast_x, 1),
        "ast_y_mm2": round(ast_y, 1),
        "bar_dia": bar_dia,
        "spacing_x_mm": int(sx),
        "spacing_y_mm": int(sy),
        "tau_v1": round(tau_v1, 3),
        "tau_c": round(tau_c, 3),
        "one_way_ok": one_way_ok,
        "tau_v2": round(tau_v2, 3),
        "tau_c_punch": round(tau_c_punch, 3),
        "two_way_ok": two_way_ok,
        "all_ok": bearing_ok and one_way_ok and two_way_ok,
    }


def beam_svg(b_mm: float, D_mm: float, n_main: int, main_dia: int, n_comp: int, stirrup_dia: int) -> str:
    """SVG cross-section sketch of reinforced concrete beam."""
    w, h = 280, 220
    scale = min(130.0 / max(b_mm, 1), 150.0 / max(D_mm, 1))
    bw, dh = b_mm * scale, D_mm * scale
    x0, y0 = (w - bw) / 2.0, (h - dh) / 2.0 - 6
    pad = max(8.0, bw * 0.1)
    # Bottom bars
    bot_bars = ""
    for i in range(n_main):
        bx = x0 + pad + (bw - 2 * pad) * (i / max(n_main - 1, 1))
        bot_bars += f'<circle cx="{bx:.1f}" cy="{y0 + dh - pad:.1f}" r="4.2" fill="var(--bm-svg-arrow)"/>'
    top_bars = ""
    for i in range(n_comp):
        tx = x0 + pad + (bw - 2 * pad) * (i / max(n_comp - 1, 1))
        top_bars += f'<circle cx="{tx:.1f}" cy="{y0 + pad:.1f}" r="3.4" fill="var(--bm-svg-navy)"/>'
    return (
        f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:300px" font-family="Arial">'
        f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{bw:.1f}" height="{dh:.1f}" fill="var(--bm-svg-panel)" stroke="var(--bm-svg-line)" stroke-width="2"/>'
        f'<rect x="{x0 + 6:.1f}" y="{y0 + 6:.1f}" width="{bw - 12:.1f}" height="{dh - 12:.1f}" rx="4" fill="none" stroke="var(--bm-svg-green)" stroke-width="1.5"/>'
        f'{top_bars}{bot_bars}'
        f'<text x="{w / 2:.1f}" y="{y0 + dh + 18:.1f}" text-anchor="middle" font-size="11" fill="var(--bm-svg-text)">b = {b_mm:g} mm, D = {D_mm:g} mm</text>'
        f'<text x="{w / 2:.1f}" y="{y0 + dh + 32:.1f}" text-anchor="middle" font-size="10" fill="var(--bm-svg-muted)">{n_main}-T{main_dia} bottom | T{stirrup_dia} stirrups</text>'
        f'</svg>'
    )


def footing_svg(B_m: float, L_m: float, cx_mm: float, cy_mm: float, D_mm: float) -> str:
    """SVG plan sketch of isolated pad footing."""
    w, h = 280, 220
    scale = min(160.0 / max(L_m, 0.5), 140.0 / max(B_m, 0.5))
    fw, fh = L_m * scale, B_m * scale
    x0, y0 = (w - fw) / 2.0, (h - fh) / 2.0 - 8
    cw, ch = (cx_mm / 1000.0) * scale, (cy_mm / 1000.0) * scale
    return (
        f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:300px" font-family="Arial">'
        f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{fw:.1f}" height="{fh:.1f}" fill="var(--bm-svg-panel)" stroke="var(--bm-svg-line)" stroke-width="2"/>'
        f'<rect x="{x0 + (fw - cw) / 2:.1f}" y="{y0 + (fh - ch) / 2:.1f}" width="{cw:.1f}" height="{ch:.1f}" fill="var(--bm-svg-gold)" stroke="var(--bm-svg-line)" stroke-width="1.5"/>'
        f'<text x="{w / 2:.1f}" y="{y0 + fh + 18:.1f}" text-anchor="middle" font-size="11" fill="var(--bm-svg-text)">Plan: {L_m:.2f} m x {B_m:.2f} m (D = {D_mm:g} mm)</text>'
        f'</svg>'
    )


# ==============================================================================
# 2. CONCRETE MIX DESIGN (IS 10262:2019 & IS 456:2000)
# ==============================================================================

IS456_TABLE5 = {
    "Mild": {"min_grade": 20, "max_wc": 0.55, "min_cement": 300},
    "Moderate": {"min_grade": 25, "max_wc": 0.50, "min_cement": 300},
    "Severe": {"min_grade": 30, "max_wc": 0.45, "min_cement": 320},
    "Very Severe": {"min_grade": 35, "max_wc": 0.45, "min_cement": 340},
    "Extreme": {"min_grade": 40, "max_wc": 0.40, "min_cement": 360},
}

IS10262_SD = {10: 3.5, 15: 3.5, 20: 4.0, 25: 4.0, 30: 5.0, 35: 5.0, 40: 5.0, 45: 5.0, 50: 5.0}
IS10262_X = {10: 5.0, 15: 5.0, 20: 5.5, 25: 5.5, 30: 6.5, 35: 6.5, 40: 6.5, 45: 6.5, 50: 6.5}
IS10262_WATER_BASE = {10: 208.0, 20: 186.0, 40: 165.0}
IS10262_AIR = {10: 0.015, 20: 0.010, 40: 0.008}
IS10262_CA_VOL = {
    10: {"Zone I": 0.44, "Zone II": 0.46, "Zone III": 0.48, "Zone IV": 0.50},
    20: {"Zone I": 0.60, "Zone II": 0.62, "Zone III": 0.64, "Zone IV": 0.66},
    40: {"Zone I": 0.69, "Zone II": 0.71, "Zone III": 0.73, "Zone IV": 0.75},
}


def design_concrete_mix(
    fck: int,
    exposure: str,
    cement_type: str,
    msa_mm: int,
    slump_mm: float,
    zone: str,
    pumped: bool,
    admix_pct: float,
    water_red_pct: float,
    sg_cement: float,
    sg_fa: float,
    sg_ca: float,
    sg_admix: float,
    fa_moisture_pct: float,
    fa_abs_pct: float,
    ca_moisture_pct: float,
    ca_abs_pct: float,
    quality_control: str = "Good",
    custom_sd: float = 0.0,
) -> dict[str, Any]:
    """IS 10262:2019 concrete mix proportioning with exposure and field moisture adjustments."""
    exp_rules = IS456_TABLE5[exposure]
    sd = custom_sd if custom_sd > 0 else IS10262_SD.get(fck, 5.0) + (1.0 if quality_control == "Fair" else 0.0)
    x_val = IS10262_X.get(fck, 6.5)
    target_strength = max(fck + 1.65 * sd, fck + x_val)

    # Approximate IS 10262:2019 Fig. 1 (53 Grade vs 43/PPC) -> interpolate w/c from target strength
    if "53" in cement_type:
        pts_str = [60.0, 52.0, 45.0, 38.0, 33.0, 28.0, 24.0]
    else:
        pts_str = [55.0, 48.0, 41.0, 35.0, 30.0, 25.0, 21.0]
    pts_wc = [0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65]
    wc_strength = _interp_list(target_strength, list(reversed(pts_str)), list(reversed(pts_wc)))
    wc_adopted = round(min(wc_strength, exp_rules["max_wc"]), 3)
    wc_adopted = max(0.30, wc_adopted)

    # Water content
    base_w = IS10262_WATER_BASE[msa_mm]
    slump_adj = ((slump_mm - 50.0) / 25.0) * 0.03
    w_slump = base_w * (1.0 + slump_adj)
    water_ssd = round(w_slump * (1.0 - water_red_pct / 100.0), 1)

    # Cement content
    cement_calc = water_ssd / wc_adopted
    cement_adopted = round(max(cement_calc, exp_rules["min_cement"]), 1)
    cement_over_450 = cement_adopted > 450.0
    wc_effective = round(water_ssd / cement_adopted, 3)

    # Coarse aggregate volume fraction
    ca_vol_base = IS10262_CA_VOL[msa_mm][zone]
    ca_vol_adj = ca_vol_base + ((0.50 - wc_effective) / 0.05) * 0.01
    if pumped:
        ca_vol_adj *= 0.90
    ca_vol_adj = min(max(ca_vol_adj, 0.35), 0.78)

    # Absolute volume per 1 m3
    air_vol = IS10262_AIR[msa_mm]
    v_cement = cement_adopted / (sg_cement * 1000.0)
    v_water = water_ssd / 1000.0
    admix_mass = round(cement_adopted * (admix_pct / 100.0), 2)
    v_admix = admix_mass / (sg_admix * 1000.0) if admix_mass > 0 else 0.0
    v_all_agg = (1.0 - air_vol) - (v_cement + v_water + v_admix)
    if v_all_agg <= 0.3:
        raise ValueError("Total aggregate volume invalid. Check w/c ratio, slump, or specific gravities.")

    v_ca = v_all_agg * ca_vol_adj
    v_fa = v_all_agg * (1.0 - ca_vol_adj)
    ca_ssd = round(v_ca * sg_ca * 1000.0, 1)
    fa_ssd = round(v_fa * sg_fa * 1000.0, 1)

    # Site moisture correction
    fa_net = (fa_moisture_pct - fa_abs_pct) / 100.0
    ca_net = (ca_moisture_pct - ca_abs_pct) / 100.0
    fa_site = round(fa_ssd * (1.0 + fa_net), 1)
    ca_site = round(ca_ssd * (1.0 + ca_net), 1)
    water_site = round(max(0.0, water_ssd - fa_ssd * fa_net - ca_ssd * ca_net), 1)

    return {
        "target_strength": round(target_strength, 2),
        "sd_used": round(sd, 2),
        "exposure_min_grade": exp_rules["min_grade"],
        "grade_ok": fck >= exp_rules["min_grade"],
        "max_wc_exposure": exp_rules["max_wc"],
        "min_cement_exposure": exp_rules["min_cement"],
        "wc_adopted": wc_effective,
        "cement_over_450": cement_over_450,
        "cement_kg": cement_adopted,
        "water_ssd_kg": water_ssd,
        "fa_ssd_kg": fa_ssd,
        "ca_ssd_kg": ca_ssd,
        "admix_kg": admix_mass,
        "water_site_kg": water_site,
        "fa_site_kg": fa_site,
        "ca_site_kg": ca_site,
        "ratio_str": f"1 : {fa_ssd / cement_adopted:.2f} : {ca_ssd / cement_adopted:.2f}",
        "density_kg_m3": round(cement_adopted + water_ssd + fa_ssd + ca_ssd + admix_mass, 1),
    }


def mix_svg(cement: float, water: float, fa: float, ca: float) -> str:
    """Horizontal stacked bar SVG showing 1 m3 concrete mass proportions."""
    tot = max(cement + water + fa + ca, 1.0)
    w, h = 620, 74
    items = [("Cement", cement, "var(--bm-svg-navy)"), ("Water", water, "var(--bm-svg-blue)"), ("Fine Agg.", fa, "var(--bm-svg-gold)"), ("Coarse Agg.", ca, "var(--bm-svg-green)")]
    x = 10.0
    bar_w = w - 20.0
    bars, leg = "", ""
    for idx, (lbl, val, col) in enumerate(items):
        seg = bar_w * val / tot
        bars += f'<rect x="{x:.1f}" y="10" width="{seg:.1f}" height="24" fill="{col}"/>'
        lx = 10 + idx * 150
        leg += f'<rect x="{lx}" y="46" width="12" height="12" rx="2" fill="{col}"/><text x="{lx + 16}" y="56" font-size="11" fill="var(--bm-svg-text)">{lbl}: {val:,.0f} kg</text>'
        x += seg
    return f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w}px" font-family="Arial">{bars}{leg}</svg>'


# ==============================================================================
# 3. RETAINING WALL STABILITY & CANTILEVER CHECK
# ==============================================================================

def design_retaining_wall(
    wall_type: str,
    H_m: float,
    t_top_m: float,
    t_base_m: float,
    t_slab_m: float,
    toe_m: float,
    heel_m: float,
    gamma_soil: float,
    phi_deg: float,
    beta_deg: float,
    surcharge_kpa: float,
    mu_base: float,
    sbc_kpa: float,
    gamma_wall: float,
    include_passive: bool = False,
    embed_m: float = 0.0,
    fos_ot_req: float = 2.0,
    fos_sl_req: float = 1.5,
) -> dict[str, Any]:
    """Rankine retaining wall stability (Overturning, Sliding, Bearing & Eccentricity)."""
    if beta_deg >= phi_deg:
        raise ValueError("Backfill slope angle beta must be strictly less than soil friction angle phi.")

    B = toe_m + t_base_m + heel_m
    H_eff = H_m + (t_slab_m if wall_type == "Cantilever RCC" else 0.0)
    stem_h = H_m

    phi = math.radians(phi_deg)
    beta = math.radians(beta_deg)
    cos_b = math.cos(beta)
    rad = math.sqrt(max(0.0, cos_b ** 2 - math.cos(phi) ** 2))
    ka = cos_b * (cos_b - rad) / (cos_b + rad)
    kp = (1.0 + math.sin(phi)) / (1.0 - math.sin(phi))

    # Active earth thrust acting on total effective height at back of heel
    h_heel_extra = heel_m * math.tan(beta)
    h_act = H_eff + h_heel_extra
    pa_soil = 0.5 * ka * gamma_soil * (h_act ** 2)
    pa_sur = ka * surcharge_kpa * h_act

    pah_soil = pa_soil * math.cos(beta)
    pav_soil = pa_soil * math.sin(beta)
    pah_sur = pa_sur * math.cos(beta)
    pav_sur = pa_sur * math.sin(beta)

    p_horiz = pah_soil + pah_sur
    m_overturn = pah_soil * (h_act / 3.0) + pah_sur * (h_act / 2.0)

    # Vertical stabilizing components and moments about toe (x = 0)
    components = []
    # Stem split into rectangle + triangle
    w_stem_rect = t_top_m * stem_h * gamma_wall
    x_stem_rect = toe_m + (t_base_m - t_top_m) + t_top_m / 2.0 if wall_type == "Cantilever RCC" else toe_m + t_top_m / 2.0
    # Wait: For Cantilever, vertical back face is common, batter at front face; for Gravity, vertical front or battered back.
    # Let's keep vertical back face at x = toe + t_base for clean geometry!
    x_stem_rect = toe_m + (t_base_m - t_top_m) + t_top_m / 2.0
    components.append(("Stem (rect.)", w_stem_rect, x_stem_rect))

    if t_base_m > t_top_m:
        w_stem_tri = 0.5 * (t_base_m - t_top_m) * stem_h * gamma_wall
        x_stem_tri = toe_m + (2.0 / 3.0) * (t_base_m - t_top_m)
        components.append(("Stem (batter)", w_stem_tri, x_stem_tri))

    if wall_type == "Cantilever RCC" and t_slab_m > 0:
        w_slab = B * t_slab_m * gamma_wall
        components.append(("Base slab", w_slab, B / 2.0))

    if heel_m > 0:
        w_soil_heel = heel_m * stem_h * gamma_soil
        components.append(("Backfill on heel", w_soil_heel, toe_m + t_base_m + heel_m / 2.0))
        if beta_deg > 0:
            w_wedge = 0.5 * heel_m * h_heel_extra * gamma_soil
            components.append(("Sloped backfill wedge", w_wedge, toe_m + t_base_m + (2.0 / 3.0) * heel_m))
        if surcharge_kpa > 0:
            w_sur_heel = surcharge_kpa * heel_m
            components.append(("Surcharge on heel", w_sur_heel, toe_m + t_base_m + heel_m / 2.0))

    if pav_soil + pav_sur > 0:
        components.append(("Active vertical component", pav_soil + pav_sur, B))

    sum_v = sum(w for _, w, _ in components)
    m_resist = sum(w * x for _, w, x in components)

    pp = 0.5 * kp * gamma_soil * (embed_m ** 2) if (include_passive and embed_m > 0) else 0.0
    fos_ot = m_resist / m_overturn if m_overturn > 0 else 99.0
    fos_sl = (mu_base * sum_v + pp) / p_horiz if p_horiz > 0 else 99.0

    x_bar = (m_resist - m_overturn) / sum_v
    ecc = (B / 2.0) - x_bar
    no_tension = abs(ecc) <= (B / 6.0) + 1e-9
    if abs(ecc) <= B / 6.0:
        q_max = (sum_v / B) * (1.0 + 6.0 * ecc / B)
        q_min = (sum_v / B) * (1.0 - 6.0 * ecc / B)
    else:
        # Cracked base redistribution when resultant falls outside middle third
        q_max = (2.0 * sum_v) / (3.0 * max(x_bar, 0.05))
        q_min = 0.0
    bearing_ok = q_max <= sbc_kpa

    # Stem base moment & shear for cantilever check
    pa_stem = 0.5 * ka * gamma_soil * (stem_h ** 2) * math.cos(beta)
    pa_stem_sur = ka * surcharge_kpa * stem_h * math.cos(beta)
    stem_shear_kn = pa_stem + pa_stem_sur
    stem_moment_knm = pa_stem * (stem_h / 3.0) + pa_stem_sur * (stem_h / 2.0)

    return {
        "B_m": round(B, 3),
        "H_eff_m": round(h_act, 3),
        "ka": round(ka, 4),
        "kp": round(kp, 3),
        "p_horiz_kn": round(p_horiz, 2),
        "sum_v_kn": round(sum_v, 2),
        "m_overturn_knm": round(m_overturn, 2),
        "m_resist_knm": round(m_resist, 2),
        "fos_ot": round(fos_ot, 2),
        "fos_ot_ok": fos_ot >= fos_ot_req,
        "fos_sl": round(fos_sl, 2),
        "fos_sl_ok": fos_sl >= fos_sl_req,
        "ecc_m": round(ecc, 3),
        "ecc_limit_m": round(B / 6.0, 3),
        "no_tension_ok": no_tension,
        "q_max_kpa": round(q_max, 2),
        "q_min_kpa": round(q_min, 2),
        "bearing_ok": bearing_ok,
        "stem_shear_kn": round(stem_shear_kn, 2),
        "stem_moment_knm": round(stem_moment_knm, 2),
        "components": [{"Component": c, "Weight V (kN/m)": round(w, 2), "Lever Arm x (m)": round(x, 3), "Moment (kNm/m)": round(w * x, 2)} for c, w, x in components],
        "all_ok": (fos_ot >= fos_ot_req) and (fos_sl >= fos_sl_req) and no_tension and bearing_ok,
    }


def retaining_wall_svg(
    wall_type: str,
    H_m: float,
    t_top_m: float,
    t_base_m: float,
    t_slab_m: float,
    toe_m: float,
    heel_m: float,
    q_max: float,
    q_min: float,
) -> str:
    """SVG technical cross-section of retaining wall + earth pressure & base bearing diagrams."""
    B = toe_m + t_base_m + heel_m
    H_tot = H_m + (t_slab_m if wall_type == "Cantilever RCC" else 0.0)
    w, h = 420, 290
    scale = min(190.0 / max(B, 1.0), 175.0 / max(H_tot, 1.0))
    ox, oy = 70.0, 215.0  # toe bottom-left
    X = lambda xm: ox + xm * scale
    Y = lambda ym: oy - ym * scale

    if wall_type == "Cantilever RCC":
        pts = [
            (0, 0), (B, 0), (B, t_slab_m), (toe_m + t_base_m, t_slab_m),
            (toe_m + t_base_m, H_tot), (toe_m + t_base_m - t_top_m, H_tot),
            (toe_m, t_slab_m), (0, t_slab_m),
        ]
    else:
        pts = [
            (0, 0), (B, 0), (toe_m + t_base_m, 0),
            (toe_m + t_base_m, H_tot), (toe_m + t_base_m - t_top_m, H_tot), (0, 0),
        ]
    poly = " ".join(f"{X(px):.1f},{Y(py):.1f}" for px, py in pts)

    # Soil backfill shading
    soil_x1, soil_x2 = X(toe_m + t_base_m), X(B + 0.5)
    soil_y1, soil_y2 = Y(H_tot), Y(t_slab_m if wall_type == "Cantilever RCC" else 0.0)
    soil_rect = f'<rect x="{soil_x1:.1f}" y="{soil_y1:.1f}" width="{max(soil_x2 - soil_x1, 10):.1f}" height="{max(soil_y2 - soil_y1, 10):.1f}" fill="var(--bm-svg-soil)" opacity="0.65"/>'

    # Bearing diagram below base
    q_ref = max(q_max, q_min, 1.0)
    d_max = 36.0 * max(q_max, 0.0) / q_ref
    d_min = 36.0 * max(q_min, 0.0) / q_ref
    bear_poly = f"{X(0):.1f},{oy + 6:.1f} {X(B):.1f},{oy + 6:.1f} {X(B):.1f},{oy + 6 + d_min:.1f} {X(0):.1f},{oy + 6 + d_max:.1f}"

    return (
        f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w}px" font-family="Arial">'
        f'{soil_rect}'
        f'<polygon points="{poly}" fill="var(--bm-svg-fill)" stroke="var(--bm-svg-line)" stroke-width="2"/>'
        f'<polygon points="{bear_poly}" fill="var(--bm-svg-fill)" stroke="var(--bm-svg-green)" stroke-width="1.5"/>'
        f'<text x="{X(0):.1f}" y="{oy + 56:.1f}" font-size="10" fill="var(--bm-svg-text)">q_max={q_max:.1f} kPa</text>'
        f'<text x="{X(B) - 65:.1f}" y="{oy + 56:.1f}" font-size="10" fill="var(--bm-svg-text)">q_min={q_min:.1f} kPa</text>'
        f'<text x="{X(B / 2):.1f}" y="{oy + 70:.1f}" text-anchor="middle" font-size="11" fill="var(--bm-svg-muted)">Base width B = {B:.2f} m | Height H = {H_tot:.2f} m</text>'
        f'</svg>'
    )


# ==============================================================================
# 4. SEISMIC BASE SHEAR (IS 1893:2016 PART 1 & NBC 105:2020)
# ==============================================================================

IS1893_ZONES = {"Zone II (0.10)": 0.10, "Zone III (0.16)": 0.16, "Zone IV (0.24)": 0.24, "Zone V (0.36)": 0.36}


def spectral_sa_g_is1893(T: float, soil_type: str) -> float:
    """Design acceleration coefficient Sa/g for 5% damping (Equivalent Static Method, IS 1893:2016 Cl. 6.4.2)."""
    t = max(float(T), 0.0)
    if t <= 0.10:
        return 1.0 + 15.0 * t
    if "Rock" in soil_type or "I" == soil_type:
        if t <= 0.40:
            return 2.50
        if t <= 4.00:
            return 1.00 / t
        return 0.25
    if "Medium" in soil_type or "II" == soil_type:
        if t <= 0.55:
            return 2.50
        if t <= 4.00:
            return 1.36 / t
        return 0.34
    # Soft soil (Type III)
    if t <= 0.67:
        return 2.50
    if t <= 4.00:
        return 1.67 / t
    return 0.42


# NBC 105:2020 Spectral shape factor Ch(T) parameters (Ta, Tc, alpha, k)
NBC105_SOIL = {
    "Soil A (Hard/Rock)": (0.10, 0.50, 2.50, 1.8),
    "Soil B (Medium)": (0.10, 0.70, 2.50, 1.8),
    "Soil C (Soft)": (0.10, 1.00, 2.50, 1.8),
    "Soil D (Very Soft)": (0.50, 2.00, 2.25, 2.0),
}


def ch_nbc105(T: float, soil_type: str) -> float:
    """Spectral shape factor Ch(T) per NBC 105:2020 Section 4.1.2."""
    ta, tc, alpha, _k = NBC105_SOIL[soil_type]
    t = max(float(T), 0.0)
    if t < ta:
        return alpha if soil_type == "Soil D (Very Soft)" else (1.0 + (alpha - 1.0) * t / ta)
    if t <= tc:
        return alpha
    if t <= 6.0:
        return alpha * (tc / t)
    return alpha * (tc / 6.0)


def compute_seismic_base_shear(
    code: str,
    z_val: float,
    importance: float,
    r_factor: float,
    soil_type: str,
    T_period: float,
    stories_df: pd.DataFrame,
    nbc_omega: float = 1.5,
) -> dict[str, Any]:
    """Compute Ah / Cd, base shear VB, and floor-by-floor lateral forces Qi, story shear Vi, overturning Mi."""
    d = stories_df.dropna(subset=["Floor"]).copy()
    d["Height h_i (m)"] = pd.to_numeric(d["Height h_i (m)"], errors="coerce").fillna(0.0)
    d["Seismic Weight W_i (kN)"] = pd.to_numeric(d["Seismic Weight W_i (kN)"], errors="coerce").fillna(0.0)
    d = d[d["Seismic Weight W_i (kN)"] > 0].sort_values("Height h_i (m)").reset_index(drop=True)
    if d.empty:
        raise ValueError("Enter at least one floor with positive seismic weight.")

    total_w = float(d["Seismic Weight W_i (kN)"].sum())

    if "IS 1893" in code:
        sa_g = spectral_sa_g_is1893(T_period, soil_type)
        ah = (z_val / 2.0) * (importance / r_factor) * sa_g
        k_exp = 2.0
        coeff_label = "Ah (IS 1893:2016)"
    else:
        # NBC 105:2020 ULS equivalent static coefficient Cd(T) = C(T) / (R_mu * Omega_u)
        sa_g = ch_nbc105(T_period, soil_type)
        c_t = sa_g * z_val * importance
        ah = c_t / (r_factor * nbc_omega)
        # NBC 105 Cl. 6.3 exponent k: 1.0 for T<=0.5, 2.0 for T>=2.5, linear between
        if T_period <= 0.5:
            k_exp = 1.0
        elif T_period >= 2.5:
            k_exp = 2.0
        else:
            k_exp = 1.0 + 0.5 * (T_period - 0.5)
        coeff_label = "Cd(T) (NBC 105:2020 ULS)"

    vb = ah * total_w
    whk = d["Seismic Weight W_i (kN)"] * (d["Height h_i (m)"] ** k_exp)
    sum_whk = float(whk.sum())
    if sum_whk <= 0:
        d["Lateral Force Q_i (kN)"] = round(vb / len(d), 2)
    else:
        d["Lateral Force Q_i (kN)"] = (vb * whk / sum_whk).round(2)

    # Cumulative story shear from top down, and overturning moment at base
    d_top = d.iloc[::-1].copy()
    d_top["Story Shear V_i (kN)"] = d_top["Lateral Force Q_i (kN)"].cumsum().round(2)
    d = d_top.iloc[::-1].reset_index(drop=True)
    d["Base Moment Q_i*h_i (kNm)"] = (d["Lateral Force Q_i (kN)"] * d["Height h_i (m)"]).round(2)

    # Response spectrum curve
    t_grid = [round(0.05 * i, 2) for i in range(1, 61)]
    spec_rows = []
    for tg in t_grid:
        s_val = spectral_sa_g_is1893(tg, soil_type) if "IS 1893" in code else ch_nbc105(tg, soil_type)
        spec_rows.append({"T (s)": tg, "Sa/g or Ch(T)": round(s_val, 3)})

    return {
        "sa_g": round(sa_g, 3),
        "ah": round(ah, 4),
        "ah_pct": round(ah * 100.0, 2),
        "k_exp": round(k_exp, 2),
        "coeff_label": coeff_label,
        "total_weight_kn": round(total_w, 2),
        "base_shear_kn": round(vb, 2),
        "overturning_base_knm": round(float(d["Base Moment Q_i*h_i (kNm)"].sum()), 2),
        "stories": d,
        "spectrum": pd.DataFrame(spec_rows),
    }


def seismic_svg(stories: pd.DataFrame) -> str:
    """SVG elevation diagram showing floor lateral forces Qi and cumulative story shear Vi."""
    if stories.empty:
        return ""
    n = len(stories)
    w, h = 440, max(190, 48 + 30 * n)
    max_q = max(float(stories["Lateral Force Q_i (kN)"].max()), 1.0)
    bx, bw = 180.0, 120.0
    rows = ""
    base_y = h - 24.0
    step_y = (h - 46.0) / max(n, 1)

    # Building frame outline
    top_y = base_y - n * step_y
    rows += f'<rect x="{bx}" y="{top_y:.1f}" width="{bw}" height="{n * step_y:.1f}" fill="var(--bm-svg-panel)" stroke="var(--bm-svg-line)" stroke-width="2"/>'
    rows += f'<line x1="{bx - 20}" x2="{bx + bw + 20}" y1="{base_y}" y2="{base_y}" stroke="var(--bm-svg-line)" stroke-width="3"/>'

    for idx, (flr, q_val, v_val) in enumerate(
        zip(stories["Floor"], stories["Lateral Force Q_i (kN)"], stories["Story Shear V_i (kN)"])
    ):
        y = base_y - (idx + 1) * step_y
        q_val = float(q_val)
        v_val = float(v_val)
        arrow_len = max(18.0, 95.0 * q_val / max_q)
        ax1 = bx - arrow_len - 8
        ax2 = bx - 4
        rows += (
            f'<line x1="{bx}" x2="{bx + bw}" y1="{y:.1f}" y2="{y:.1f}" stroke="var(--bm-svg-muted)" stroke-width="1.5"/>'
            f'<line x1="{ax1:.1f}" x2="{ax2:.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="var(--bm-svg-arrow)" stroke-width="2.2"/>'
            f'<polygon points="{ax2:.1f},{y:.1f} {ax2 - 6:.1f},{y - 3.5:.1f} {ax2 - 6:.1f},{y + 3.5:.1f}" fill="var(--bm-svg-arrow)"/>'
            f'<text x="{ax1 - 4:.1f}" y="{y + 3:.1f}" text-anchor="end" font-size="10" fill="var(--bm-svg-arrow)">Q={q_val:,.0f} kN</text>'
            f'<text x="{bx + bw / 2:.1f}" y="{y + 12:.1f}" text-anchor="middle" font-size="9.5" fill="var(--bm-svg-text)">{html.escape(str(flr))}</text>'
            f'<text x="{bx + bw + 8:.1f}" y="{y + 3:.1f}" font-size="10" fill="var(--bm-svg-green)">V={v_val:,.0f} kN</text>'
        )
    return f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w}px" font-family="Arial">{rows}</svg>'
