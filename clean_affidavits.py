"""
Clean Affidavit_Extract_*.csv files.

Run from the folder containing the CSVs:
    python clean_affidavits.py

Cleaned copies are written to a "cleaned" subfolder; originals are untouched.
"""
import glob
import os

import pandas as pd

SRC_PATTERN = "Affidavit_Extract_*.csv"
OUT_DIR = "cleaned"

files = sorted(glob.glob(SRC_PATTERN))
if not files:
    raise SystemExit(f"No files matching {SRC_PATTERN} in {os.getcwd()}")

# Read everything as text so parcel numbers and dates are not altered.
dfs = {f: pd.read_csv(f, dtype=str, keep_default_na=False) for f in files}

# Columns that are completely empty in EVERY file, so all outputs keep the same layout.
empty_everywhere = set.intersection(*[
    {c for c in d.columns if (d[c].str.strip() == "").all()} for d in dfs.values()
])
print("Dropping empty columns:", sorted(empty_everywhere))

os.makedirs(OUT_DIR, exist_ok=True)

for f, d in dfs.items():
    # Remove empty columns and the Sale Date (yymm) column.
    d = d.drop(columns=list(empty_everywhere) + ["Sale Date (yymm)"])

    # Remove a leading "14" from parcel numbers (leaves values like ##INVALID## alone).
    d["Parcel Number"] = d["Parcel Number"].str.replace(r"^14", "", regex=True)

    # Dates are M/DD/YY or MM/DD/YY with no separators and no leading zero
    # (52407 = 5/24/07), so pad to 6 digits before parsing.
    dt = pd.to_datetime(d["Sale Document Date"].str.zfill(6), format="%m%d%y", errors="coerce")
    bad = dt.isna() & (d["Sale Document Date"].str.strip() != "")
    print(f"{f}: {len(d)} rows, {d.shape[1]} columns, unparseable dates: {bad.sum()}")
    d["Sale Document Date"] = dt.dt.strftime("%m/%d/%Y")

    # Dollar sign and thousands separator on sale price.
    d["Sale Price (no cents)"] = d["Sale Price (no cents)"].apply(
        lambda x: f"${int(x):,}" if x.strip() else ""
    )

    d.to_csv(os.path.join(OUT_DIR, f), index=False)

print(f"Done. Cleaned files are in ./{OUT_DIR}/")
