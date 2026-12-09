"""Splice token-based brand CSS into core/brand.py."""
import re
from pathlib import Path

root = Path("core")
inc = (root / "brand_css_new.inc").read_text(encoding="utf-8")

# Extract the three sections delimited by *_START_MARKER / *_END_MARKER.
# Keys are the exact variable names as they appear in brand.py.
raw = {}
for name in ("CSS", "WORKSPACE", "PRINT"):
    pat = re.compile(f"{name}_START_MARKER\\n(.*?)\\n{name}_END_MARKER", re.S)
    m = pat.search(inc)
    if not m:
        raise SystemExit(f"marker section {name} not found")
    raw[name] = m.group(1)
sections = {"CSS": raw["CSS"], "WORKSPACE_CSS": raw["WORKSPACE"], "PRINT_CSS": raw["PRINT"]}

p = root / "brand.py"
src = p.read_text(encoding="utf-8")

# 1) Import design tokens
anchor = "from pathlib import Path\n\n"
assert anchor in src
src = src.replace(anchor, "from pathlib import Path\n\nfrom core.design_tokens import theme_block, SVG_CLASSES_CSS\n\n", 1)

# 2) Replace the three CSS constants (index-based to avoid regex escape quirks)
for var, css in sections.items():
    key = f'{var} = """'
    start = src.find(key)
    if start < 0:
        raise SystemExit(f"could not find {key}")
    start += len(key)
    end = src.find('"""', start)
    if end < 0:
        raise SystemExit(f"could not close {var}")
    src = src[:start] + css + src[end:]
    print(var, "replaced OK")

# 3) shell() HTML <style> should include light-mode tokens + SVG classes
old_style = 'f"<style>{CSS}{PRINT_CSS}</style>'
new_style = 'f"<style>{theme_block(False)}{CSS}{PRINT_CSS}{SVG_CLASSES_CSS}</style>'
assert old_style in src
src = src.replace(old_style, new_style, 1)

# 4) sign_html inline colour -> token (resolves via theme_block in shell HTML)
old_span = "<span style='color:#64748B'>Date: ____________</span>"
new_span = "<span style='color:var(--bm-muted)'>Date: ____________</span>"
assert old_span in src
src = src.replace(old_span, new_span, 1)

# 5) print_button button inline colours -> tokens (light context)
old_btn = "background:#13294B;color:#fff;border:0;"
new_btn = "background:var(--bm-button-bg);color:var(--bm-button-text);border:0;"
assert old_btn in src
src = src.replace(old_btn, new_btn, 1)

# give print_button's standalone iframe its own light token block
old_show = "        \"<button onclick='go()' style=\\\""
new_show = "        \"<style>\" + theme_block(False) + \"</style>\"\n        \"<button onclick='go()' style=\\\""
assert old_show in src
src = src.replace(old_show, new_show, 1)

p.write_text(src, encoding="utf-8")
print("brand.py CSS spliced OK")
