"""Jobs, establishments and pay by county, 1990 to 2025, from the Bureau of Labor Statistics' Quarterly Census of
Employment and Wages (QCEW): county totals, all ownerships (agglvl 70, own_code 0, industry 10). The three held
files (1990 to 2014, 2015 to 2024, 2025) are joined into one annual series; a row the BLS did not disclose is kept
and marked, never filled.

Run from the repository root:  python3 pipeline/qcew_county.py RAW_DIR
"""
import csv
import json
import sys

RAW = sys.argv[1] if len(sys.argv) > 1 else "raw"
FILES = ["QCEW_NEPA_county_totals_1990_2014.csv", "QCEW_NEPA_county_totals_2015_2024.csv",
         "QCEW_NEPA_county_totals_2025.csv"]
out, seen = [], set()
for fn in FILES:
    for r in csv.DictReader(open(RAW + "/" + fn, encoding="utf-8-sig")):
        assert r["agglvl_code"] == "70" and r["own_code"] == "0" and r["industry_code"] == "10", (fn, r)
        key = (r["cty"], int(r["year"]))
        assert key not in seen, ("duplicate", key)
        seen.add(key)
        sup = r.get("disclosure_code", "").strip() == "N"
        num = lambda k: None if sup or r[k] == "" else int(r[k])
        out.append({"cty": r["cty"], "county": r["county"], "year": int(r["year"]), "suppressed": sup,
                    "establishments": num("annual_avg_estabs"), "jobs": num("annual_avg_emplvl"),
                    "total_wages": num("total_annual_wages"), "avg_annual_pay": num("avg_annual_pay"),
                    "avg_weekly_wage": num("annual_avg_wkly_wage")})
out.sort(key=lambda r: (r["county"], r["year"]))
years = sorted({r["year"] for r in out})
counties = sorted({r["county"] for r in out})
assert len(counties) == 10 and years[0] == 1990 and years[-1] == 2025, (counties, years[0], years[-1])
assert len(out) == 10 * len(years), len(out)
json.dump(out, open("data/qcew_county.json", "w"), separators=(",", ":"))
with open("data/qcew_county.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
    w.writeheader(); w.writerows(out)
print("rows", len(out), "| years", years[0], "to", years[-1], "| suppressed", sum(r["suppressed"] for r in out))
reg = {y: sum(r["jobs"] or 0 for r in out if r["year"] == y) for y in (1990, 2000, 2010, 2019, 2024, 2025)}
print("region jobs", reg)
