"""Recolour SVG generator functions in core/design.py and core/bbs.py.

Hard-coded hex colours in fill/stroke attributes are replaced with
var(--bm-svg-*) custom properties, which resolve against the theme tokens
injected on :root by core.ui.apply_theme / core.brand.theme_block(False).
"""
from pathlib import Path

DESIGN_PAIRS = [
    # beam_svg
    ('r="4.2" fill="{RED}"/>', 'r="4.2" fill="var(--bm-svg-arrow)"/>'),
    ('r="3.4" fill="{NAVY}"/>', 'r="3.4" fill="var(--bm-svg-navy)"/>'),
    ('fill="#F1F5F9" stroke="{NAVY}" stroke-width="2"/>', 'fill="var(--bm-svg-panel)" stroke="var(--bm-svg-line)" stroke-width="2"/>'),
    ('fill="none" stroke="{GREEN}" stroke-width="1.5"/>', 'fill="none" stroke="var(--bm-svg-green)" stroke-width="1.5"/>'),
    ('fill="{NAVY}">b = {b_mm:g}', 'fill="var(--bm-svg-text)">b = {b_mm:g}'),
    ('fill="{SLATE}">{n_main}-T', 'fill="var(--bm-svg-muted)">{n_main}-T'),
    # footing_svg
    ('fill="{GOLD}" stroke="{NAVY}" stroke-width="1.5"/>', 'fill="var(--bm-svg-gold)" stroke="var(--bm-svg-line)" stroke-width="1.5"/>'),
    ('fill="{NAVY}">Plan:', 'fill="var(--bm-svg-text)">Plan:'),
    # mix_svg
    ('items = [("Cement", cement, NAVY), ("Water", water, "#2563EB"), ("Fine Agg.", fa, GOLD), ("Coarse Agg.", ca, GREEN)]',
     'items = [("Cement", cement, "var(--bm-svg-navy)"), ("Water", water, "var(--bm-svg-blue)"), ("Fine Agg.", fa, "var(--bm-svg-gold)"), ("Coarse Agg.", ca, "var(--bm-svg-green)")]'),
    ('fill="{NAVY}">{lbl}: {val:,.0f} kg</text>', 'fill="var(--bm-svg-text)">{lbl}: {val:,.0f} kg</text>'),
    # retaining_wall_svg
    ('fill="#FEF3C7" opacity="0.65"/>', 'fill="var(--bm-svg-soil)" opacity="0.65"/>'),
    ('fill="#CBD5E1" stroke="{NAVY}" stroke-width="2"/>', 'fill="var(--bm-svg-fill)" stroke="var(--bm-svg-line)" stroke-width="2"/>'),
    ('fill="#D9F2E8" stroke="{GREEN}" stroke-width="1.5"/>', 'fill="var(--bm-svg-fill)" stroke="var(--bm-svg-green)" stroke-width="1.5"/>'),
    ('fill="{NAVY}">q_max={q_max:.1f} kPa</text>', 'fill="var(--bm-svg-text)">q_max={q_max:.1f} kPa</text>'),
    ('fill="{NAVY}">q_min={q_min:.1f} kPa</text>', 'fill="var(--bm-svg-text)">q_min={q_min:.1f} kPa</text>'),
    ('fill="{SLATE}">Base width B = {B:.2f} m', 'fill="var(--bm-svg-muted)">Base width B = {B:.2f} m'),
    # seismic_svg
    ('stroke="{NAVY}" stroke-width="3"/>', 'stroke="var(--bm-svg-line)" stroke-width="3"/>'),
    ('stroke="{BORDER}" stroke-width="1.5"/>', 'stroke="var(--bm-svg-muted)" stroke-width="1.5"/>'),
    ('stroke="{RED}" stroke-width="2.2"/>', 'stroke="var(--bm-svg-arrow)" stroke-width="2.2"/>'),
    ('points="{ax2:.1f},{y:.1f} {ax2 - 6:.1f},{y - 3.5:.1f} {ax2 - 6:.1f},{y + 3.5:.1f}" fill="{RED}"/>',
     'points="{ax2:.1f},{y:.1f} {ax2 - 6:.1f},{y - 3.5:.1f} {ax2 - 6:.1f},{y + 3.5:.1f}" fill="var(--bm-svg-arrow)"/>'),
    ('fill="{RED}">Q={q_val:,.0f} kN</text>', 'fill="var(--bm-svg-arrow)">Q={q_val:,.0f} kN</text>'),
    ('fill="{NAVY}">{html.escape(str(flr))}</text>', 'fill="var(--bm-svg-text)">{html.escape(str(flr))}</text>'),
    ('fill="{GREEN}">V={v_val:,.0f} kN</text>', 'fill="var(--bm-svg-green)">V={v_val:,.0f} kN</text>'),
]

BBS_PAIRS = [
    ('fill="none" stroke="#13294B" stroke-width="2.5"', 'fill="none" stroke="var(--bm-svg-line)" stroke-width="2.5"'),
    ('fill="#13294B" stroke="none" font-family="Arial" font-size="9"', 'fill="var(--bm-svg-text)" stroke="none" font-family="Arial" font-size="9"'),
]


def apply_pairs(path, pairs, global_pairs=None):
    p = Path(path)
    s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        n = s.count(old)
        if n != 1:
            raise SystemExit(f"{path}: expected 1 occurrence of {old!r}, found {n}")
        s = s.replace(old, new, 1)
    if global_pairs:
        for old, new in (global_pairs or []):
            s = s.replace(old, new)  # replace all
    p.write_text(s, encoding="utf-8")
    print(f"{path}: {len(pairs)} targeted + {len(global_pairs or [])} global replacements applied")


DQ = chr(34)  # double quote, avoids JSON/escaping issues for HTML attributes
DESIGN_GLOBAL = [
    # footing_svg frame AND seismic_svg frame share this identical string
    (f"fill={DQ}#F8FAFC{DQ} stroke={DQ}{{NAVY}}{DQ} stroke-width={DQ}2{DQ}/>",
     f"fill={DQ}var(--bm-svg-panel){DQ} stroke={DQ}var(--bm-svg-line){DQ} stroke-width={DQ}2{DQ}/>"),
]


apply_pairs("core/design.py", DESIGN_PAIRS, DESIGN_GLOBAL)
apply_pairs("core/bbs.py", BBS_PAIRS)
print("SVG recolouring complete")
apply_pairs("core/bbs.py", BBS_PAIRS)
print("SVG recolouring complete")
