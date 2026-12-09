"""BOQ loading helpers shared by billing and comparison pages."""
import re
import pandas as pd

SKIP = ("sub-total", "subtotal", "summary", "grand total", "total", "vat")
KEYS = {"Item": ["description", "particular", "item", "work"], "Unit": ["unit"], "Qty": ["quantity", "qty"], "Rate": ["rate"]}


def num(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return 0.0
    t = re.sub(r"[^\d.\-()]", "", str(v))
    m = re.search(r"\d+(?:\.\d+)?", t)
    if not m:
        return 0.0
    x = float(m.group())
    return -x if (t.startswith("(") and t.endswith(")")) or t.startswith("-") else x


def load_boq(file):
    name = getattr(file, "name", str(file)).lower()
    raw = pd.read_csv(file) if name.endswith(".csv") else pd.read_excel(file)
    cols, used = {}, set()
    for std, words in KEYS.items():
        for c in raw.columns:
            if c not in used and any(w in str(c).lower() for w in words):
                cols[std] = c; used.add(c); break
    missing = [k for k in KEYS if k not in cols]
    if missing:
        raise ValueError("Could not find column(s): " + ", ".join(missing) + ". Rename headers to Description, Unit, Quantity, Rate.")
    df = pd.DataFrame({k: raw[v] for k, v in cols.items()})
    df["Qty"], df["Rate"] = df["Qty"].map(num), df["Rate"].map(num)
    df["Item"] = df["Item"].astype(str).str.replace(r"\s*Spec:.*$", "", regex=True).str.strip()
    df["Unit"] = df["Unit"].astype(str).str.strip()
    ok = (df.Qty != 0) & (df.Rate != 0) & ~df["Item"].str.lower().str.startswith(SKIP)
    df = df[ok].reset_index(drop=True)
    df.insert(0, "Sl", range(1, len(df) + 1))
    return df


def sample_boq():
    rows = [("Clearing and grubbing", "m2", 5000, 38), ("Road cutting, ordinary soil", "m3", 8000, 295),
            ("Embankment fill", "m3", 12000, 610), ("Granular subbase", "m3", 2500, 3150),
            ("Hume pipe culvert 900 mm", "m", 90, 15400), ("Stone masonry retaining wall", "m3", 600, 12150)]
    df = pd.DataFrame(rows, columns=["Item", "Unit", "Qty", "Rate"])
    df.insert(0, "Sl", range(1, len(df) + 1))
    return df
