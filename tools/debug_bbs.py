s = open("core/bbs.py", encoding="utf-8").read()
i = s.find("stroke")
print("bbs around first stroke:", repr(s[i-60:i+40]))
print("count 'fill=\"none\" stroke=\"#13294B\" stroke-width=\"2.5\"':",
      s.count('fill="none" stroke="#13294B" stroke-width="2.5"'))
# show the svg tag line
for line in s.splitlines():
    if 'viewBox="0 0 150 72"' in line:
        print("SVG TAG LINE:", repr(line))
