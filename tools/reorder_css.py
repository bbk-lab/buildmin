from pathlib import Path
p = Path("core/ui_css_new.inc")
s = p.read_text(encoding="utf-8")

# Markers that delimit the three logical chunks (in logical order).
logical = [
    "@import url",
    "/* ---------- Project information strip ---------- */",
    "/* ---------- Home: hero panel ---------- */",
]
# Current file order positions of each marker.
pos = {m: s.find(m) for m in logical}
assert all(v >= 0 for v in pos.values()), pos

# Segments in current file order.
ordered_markers = sorted(logical, key=lambda m: pos[m])
segments = []
for i, m in enumerate(ordered_markers):
    start = pos[m]
    end = pos[ordered_markers[i + 1]] if i + 1 < len(ordered_markers) else len(s)
    segments.append((m, s[start:end]))

# Identify each segment by its leading marker and reassemble in logical order.
by_marker = dict(segments)
out = "".join(by_marker[m] for m in logical)
if not out.endswith("\n"):
    out += "\n"
p.write_text(out, encoding="utf-8")
print("reordered OK; len", len(out))
print("starts with:", repr(out[:40]))
