"""Splice the token-based CSS (core/ui_css_new.inc) into core/ui.py."""
import re
from pathlib import Path

root = Path("core")
css = (root / "ui_css_new.inc").read_text(encoding="utf-8")
new_css_block = 'CSS = """\n' + css + '"""\n\n\ndef theme():'

p = root / "ui.py"
src = p.read_text(encoding="utf-8")

pattern = re.compile(r'CSS = """.*?\n"""\n\n\ndef theme\(\):', re.S)
m = pattern.search(src)
if not m:
    raise SystemExit("CSS block not found in ui.py")
src2 = pattern.sub(new_css_block, src, count=1)

# theme() must also emit the SVG token classes
old_theme = '    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)'
new_theme = '    st.markdown(f"<style>{CSS}{SVG_CLASSES_CSS}</style>", unsafe_allow_html=True)'
if old_theme not in src2:
    raise SystemExit("theme() line not found")
src2 = src2.replace(old_theme, new_theme, 1)

p.write_text(src2, encoding="utf-8")
print("ui.py CSS spliced OK")
