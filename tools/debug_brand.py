import re
from pathlib import Path
src = Path("core/brand.py").read_text(encoding="utf-8")
for var in ["CSS", "WORKSPACE_CSS", "PRINT_CSS"]:
    pat = re.compile(var + r' = """.*?"""', re.S)
    m = pat.search(src)
    print(var, "match:", bool(m), "span:", m.span() if m else None)
    if m:
        print("   starts:", repr(m.group(0)[:60]))
