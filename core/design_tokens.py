"""Central design-token colour system for BuildMinAI.

Single source of truth for every colour used across the application, in both
Light Mode and Dark Mode.  Components consume these CSS variables
(``--bm-*``) instead of hard-coded hex colours, so changing one token updates
every page consistently.

``theme_block(is_dark=False)`` emits a ``:root { ... }`` block that
:func:`core.ui.apply_theme` injects into the live app; :func:`core.brand.shell`
injects the light-mode block into every generated print / preview HTML document
so reports are theme-correct too.  ``SVG_CLASSES_CSS`` provides theme-bound
classes for SVG diagrams, labels, arrows and annotations.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Brand accent palette (design identity preserved; mapped per theme below)
# ---------------------------------------------------------------------------
NAVY = "#13294B"
GOLD = "#FFD23F"
GREEN = "#126B52"
RED = "#9C2118"
SLATE = "#51627C"
BLUE = "#2563EB"

# Semantic status colours (light-mode base; dark mode adapts for contrast)
OK_BG_LIGHT = "#D9F2E8"; OK_TEXT_LIGHT = "#126B52"; OK_BORDER_LIGHT = "#126B52"
WARN_BG_LIGHT = "#FEF3C7"; WARN_TEXT_LIGHT = "#92400E"; WARN_BORDER_LIGHT = "#92400E"
ERR_BG_LIGHT = "#FBE0DD"; ERR_TEXT_LIGHT = "#9C2118"; ERR_BORDER_LIGHT = "#9C2118"
INFO_BG_LIGHT = "#F8FAFC"; INFO_TEXT_LIGHT = "#13294B"; INFO_BORDER_LIGHT = "#C9D3E0"

OK_BG_DARK = "#064E3B"; OK_TEXT_DARK = "#D1FAE5"; OK_BORDER_DARK = "#10B981"
WARN_BG_DARK = "#451A03"; WARN_TEXT_DARK = "#FDE68A"; WARN_BORDER_DARK = "#F59E0B"
ERR_BG_DARK = "#450A0A"; ERR_TEXT_DARK = "#FECACA"; ERR_BORDER_DARK = "#EF4444"
INFO_BG_DARK = "#1E2D43"; INFO_TEXT_DARK = "#F1F5F9"; INFO_BORDER_DARK = "#34465F"

# ---------------------------------------------------------------------------
# Token values per theme
# ---------------------------------------------------------------------------
LIGHT = {
    # Structure
    "--bm-bg": "#F3F7FC",
    "--bm-secondary": "#FFFFFF",
    "--bm-card": "#FFFFFF",
    "--bm-panel": "#F1F5F9",
    # Text
    "--bm-text": "#13294B",
    "--bm-text-inverse": "#FFFFFF",
    "--bm-muted": "#526579",
    "--bm-text-heading": "#172B4D",
    # Borders
    "--bm-border": "#D7E0EA",
    "--bm-border-light": "#EEF2F7",
    # Buttons
    "--bm-button-bg": BLUE,
    "--bm-button-text": "#FFFFFF",
    "--bm-button-hover": "#1D4ED8",
    "--bm-button-secondary-bg": "#FFFFFF",
    "--bm-button-secondary-text": "#29476F",
    "--bm-button-secondary-border": "#CBD5E1",
    # Inputs
    "--bm-input-bg": "#FFFFFF",
    "--bm-input-text": "#13294B",
    "--bm-input-border": "#D7E0EA",
    # Tables
    "--bm-table-header-bg": NAVY,
    "--bm-table-header-text": "#FFFFFF",
    "--bm-table-body-bg": "#FFFFFF",
    "--bm-table-zebra": "#F8FAFC",
    "--bm-table-border": "#DCE4F0",
    # Links
    "--bm-link": BLUE,
    # Status
    "--bm-success-bg": OK_BG_LIGHT,
    "--bm-success-text": OK_TEXT_LIGHT,
    "--bm-success-border": OK_BORDER_LIGHT,
    "--bm-warning-bg": WARN_BG_LIGHT,
    "--bm-warning-text": WARN_TEXT_LIGHT,
    "--bm-warning-border": WARN_BORDER_LIGHT,
    "--bm-error-bg": ERR_BG_LIGHT,
    "--bm-error-text": ERR_TEXT_LIGHT,
    "--bm-error-border": ERR_BORDER_LIGHT,
    "--bm-info-bg": INFO_BG_LIGHT,
    "--bm-info-text": INFO_TEXT_LIGHT,
    "--bm-info-border": INFO_BORDER_LIGHT,
    # Formulas / math expressions
    "--bm-formula-bg": "#FFFFFF",
    "--bm-formula-text": "#13294B",
    "--bm-formula-border": "#D7E0EA",
    # SVG / diagrams
    "--bm-svg-panel": "#F1F5F9",
    "--bm-svg-line": NAVY,
    "--bm-svg-fill": NAVY,
    "--bm-svg-text": "#13294B",
    "--bm-svg-muted": SLATE,
    "--bm-svg-arrow": RED,
    "--bm-svg-navy": NAVY,
    "--bm-svg-green": GREEN,
    "--bm-svg-blue": BLUE,
    "--bm-svg-gold": GOLD,
    "--bm-svg-soil": "#FEF3C7",
    # Misc
    "--bm-shadow": "rgba(19, 41, 75, 0.06)",
    "--bm-sidebar-bg": "#1E3558",
    "--bm-sidebar-text": "#E8EEF8",
    "--bm-sidebar-border": "#0A1830",
    "--bm-sidebar-hover": "#29476F",
}

DARK = {
    # Structure
    "--bm-bg": "#101827",
    "--bm-secondary": "#172337",
    "--bm-card": "#1E2D43",
    "--bm-panel": "#1E2D43",
    # Text
    "--bm-text": "#F1F5F9",
    "--bm-text-inverse": "#13294B",
    "--bm-muted": "#B7C5D8",
    "--bm-text-heading": "#F1F5F9",
    # Borders
    "--bm-border": "#34465F",
    "--bm-border-light": "#27406B",
    # Buttons
    "--bm-button-bg": BLUE,
    "--bm-button-text": "#FFFFFF",
    "--bm-button-hover": "#1D4ED8",
    "--bm-button-secondary-bg": "#1E2D43",
    "--bm-button-secondary-text": "#E8EEF8",
    "--bm-button-secondary-border": "#34465F",
    # Inputs
    "--bm-input-bg": "#1E2D43",
    "--bm-input-text": "#F1F5F9",
    "--bm-input-border": "#34465F",
    # Tables
    "--bm-table-header-bg": "#1E2D43",
    "--bm-table-header-text": "#F1F5F9",
    "--bm-table-body-bg": "#1E2D43",
    "--bm-table-zebra": "#24354F",
    "--bm-table-border": "#34465F",
    # Links
    "--bm-link": "#60A5FA",
    # Status
    "--bm-success-bg": OK_BG_DARK,
    "--bm-success-text": OK_TEXT_DARK,
    "--bm-success-border": OK_BORDER_DARK,
    "--bm-warning-bg": WARN_BG_DARK,
    "--bm-warning-text": WARN_TEXT_DARK,
    "--bm-warning-border": WARN_BORDER_DARK,
    "--bm-error-bg": ERR_BG_DARK,
    "--bm-error-text": ERR_TEXT_DARK,
    "--bm-error-border": ERR_BORDER_DARK,
    "--bm-info-bg": INFO_BG_DARK,
    "--bm-info-text": INFO_TEXT_DARK,
    "--bm-info-border": INFO_BORDER_DARK,
    # Formulas / math expressions
    "--bm-formula-bg": "#1E2D43",
    "--bm-formula-text": "#F1F5F9",
    "--bm-formula-border": "#34465F",
    # SVG / diagrams
    "--bm-svg-panel": "#1E2D43",
    "--bm-svg-line": "#E2E8F0",
    "--bm-svg-fill": "#E2E8F0",
    "--bm-svg-text": "#F1F5F9",
    "--bm-svg-muted": "#94A3B8",
    "--bm-svg-arrow": "#F87171",
    "--bm-svg-navy": "#E2E8F0",
    "--bm-svg-green": "#34D399",
    "--bm-svg-blue": "#60A5FA",
    "--bm-svg-gold": "#FCD34D",
    "--bm-svg-soil": "#B45309",
    # Misc
    "--bm-shadow": "rgba(0, 0, 0, 0.45)",
    "--bm-sidebar-bg": "#101827",
    "--bm-sidebar-text": "#E8EEF8",
    "--bm-sidebar-border": "#0A1830",
    "--bm-sidebar-hover": "#27406B",
}


def theme_block(is_dark: bool = False) -> str:
    """Return a ``:root { --bm-*: value; }`` CSS block for the given theme."""
    tokens = DARK if is_dark else LIGHT
    decls = "\n    ".join(f"{name}: {value};" for name, value in tokens.items())
    return f":root {{\n    {decls}\n}}"


SVG_CLASSES_CSS = """
/* ---------- SVG diagram tokens (colours follow the active theme) ---------- */
.bm-svg-panel   { fill: var(--bm-svg-panel); }
.bm-svg-line    { stroke: var(--bm-svg-line); fill: none; }
.bm-svg-fill    { fill: var(--bm-svg-fill); }
.bm-svg-text    { fill: var(--bm-svg-text); }
.bm-svg-muted   { fill: var(--bm-svg-muted); }
.bm-svg-arrow   { stroke: var(--bm-svg-arrow); fill: var(--bm-svg-arrow); }
.bm-svg-navy    { fill: var(--bm-svg-navy); }
.bm-svg-green   { fill: var(--bm-svg-green); }
.bm-svg-blue    { fill: var(--bm-svg-blue); }
.bm-svg-gold    { fill: var(--bm-svg-gold); }
.bm-svg-soil    { fill: var(--bm-svg-soil); opacity: 0.65; }

.bm-formula {
    background: var(--bm-formula-bg);
    color: var(--bm-formula-text);
    border: 1px solid var(--bm-formula-border);
    border-radius: 6px;
    padding: 4px 8px;
    display: inline-block;
    font-size: 13px;
    line-height: 1.4;
}
"""
