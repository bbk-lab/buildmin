"""Adds the new look to every page in pages/ with two lines. Safe to run more than once.

Usage (from your app folder):   python tools/apply_shell.py
A backup of each changed page is saved next to it as <name>.bak
"""
import re
import shutil
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
changed, skipped = [], []
for page in sorted((root / "pages").glob("*.py")):
    text = page.read_text(encoding="utf-8")
    if "from core.ui import shell" in text:
        skipped.append(page.name)
        continue
    m = re.search(r"^(?P<ind>[ \t]*)(?:\w+\s*=\s*)?require_login\(\)[ \t]*$", text, flags=re.M)
    if not m:
        skipped.append(page.name + " (no require_login() line found, add the two lines by hand)")
        continue
    user_var = re.match(r"^[ \t]*(\w+)\s*=", m.group(0))
    arg = f", user={user_var.group(1)}" if user_var else ""
    block = f"\nfrom core.ui import shell\nshell(__file__{arg})"
    shutil.copy(page, page.with_suffix(".py.bak"))
    page.write_text(text[:m.end()] + block + text[m.end():], encoding="utf-8")
    changed.append(page.name)
print("Updated:", *changed, sep="\n  ")
print("Skipped:", *skipped, sep="\n  ")
