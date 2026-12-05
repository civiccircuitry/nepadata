"""Average annual pay in constant dollars: QCEW average annual pay (data/qcew_county.json, made by
qcew_county.py) deflated by the BLS CPI-U for the Northeast, all items, annual average. Track A settled that the
Northeast index, not the national one, is the right deflator for this region (R1 correction).

A year is adjusted only when its index averages all twelve months. The held 2025 Northeast index averages eleven,
since BLS did not collect October 2025 prices, so 2025 is left unadjusted and the series is stated in the dollars
of the latest full year.

Run from the repository root after qcew_county.py:  python3 pipeline/real_pay.py raw
"""
import csv
import json
import sys

RAW = sys.argv[1] if len(sys.argv) > 1 else "raw"
cpi = {int(r["year"]): (float(r["index_value"]), int(r["months"]))
       for r in csv.DictReader(open(RAW + "/CPI_U_annual_1969_2026.csv", encoding="utf-8-sig"))
       if r["area"] == "northeast" and r["item"] == "all items"}
full = [y for y, (v, m) in cpi.items() if m == 12]
base = max(full)
q = json.load(open("data/qcew_county.json"))
for r in q:
    y = r["year"]
    ok = y in cpi and cpi[y][1] == 12 and r["avg_annual_pay"] is not None
    r["real_avg_annual_pay"] = round(r["avg_annual_pay"] * cpi[base][0] / cpi[y][0]) if ok else None
json.dump({"base_year": base, "rows": q}, open("data/qcew_real.json", "w"), separators=(",", ":"))
skipped = sorted({r["year"] for r in q if r["real_avg_annual_pay"] is None})
print("base year", base, "| years not adjusted:", skipped, "| index months 2025:", cpi.get(2025))
