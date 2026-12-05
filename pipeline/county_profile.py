"""The ten counties at a glance: population (Census 2000, 2010, 2020), per capita personal income (BEA), poverty
and median household income (Census SAIPE), and unemployment (BLS LAUS). One row per county, plus each source's
year, so the page can say which year every figure belongs to.

Rules:
1. Each figure is copied from its source file; only the LAUS annual rate is computed, from the twelve months of a
   year, and only for a year that has all twelve (2025 lacks October in the held file).
2. Dollars are current dollars of their own year.

Run from the repository root:  python3 pipeline/county_profile.py raw
"""
import csv
import json
import sys

RAW = sys.argv[1] if len(sys.argv) > 1 else "raw"
rd = lambda f: list(csv.DictReader(open(RAW + "/" + f, encoding="utf-8-sig")))
NAMES = {"42025": "Carbon", "42037": "Columbia", "42069": "Lackawanna", "42079": "Luzerne", "42089": "Monroe",
         "42103": "Pike", "42107": "Schuylkill", "42115": "Susquehanna", "42127": "Wayne", "42131": "Wyoming"}
prof = {c: {"cty": c, "county": n} for c, n in NAMES.items()}

# Population, Decennial Census, total population
for year, fn, col in ((2000, "Census_2000_NEPA_P001.csv", "P001001"), (2010, "Census_2010_NEPA_P1.csv", "P001001"),
                      (2020, "Census_2020_NEPA_P1.csv", "P1_001N")):
    rows = rd(fn)
    assert len(rows) == 10, fn
    for r in rows:
        c = r["state"] + r["county"]
        prof[c]["pop_%d" % year] = int(r[col])

# BEA per capita personal income, latest year
bea = rd("BEA_County_Economic_Data_Complete.csv")
by = max(int(r["Year"]) for r in bea)
for r in bea:
    if int(r["Year"]) == by:
        prof[r["FIPS"]]["pcpi"] = int(r["Per_Capita_Personal_Income_USD"])

# SAIPE poverty rate and median household income, latest year
sa = rd("SAIPE_All_Counties_1989_2024.csv")
sy = max(int(r["Year"]) for r in sa)
for r in sa:
    if int(r["Year"]) == sy:
        prof[r["cty"]]["poverty_pct"] = float(r["Poverty_Rate_Pct"])
        prof[r["cty"]]["median_hh_income"] = int(r["Median_HH_Income_USD"])

# LAUS: annual average unemployment rate for the latest year with all twelve months, and the latest month
la = rd("BLS_LAUS_LaborForce_2026.csv")
months = {}
for r in la:
    months.setdefault((r["cty"], r["year"]), []).append(r)
full = max(int(y) for (c, y), v in months.items() if len(v) == 12 and all(len(months[(cc, y)]) == 12 for cc in NAMES))
latest = max((r["year"], r["month"]) for r in la)
for c in NAMES:
    v = months[(c, str(full))]
    unemp, lf = sum(float(r["unemployed"]) for r in v), sum(float(r["labor_force"]) for r in v)
    prof[c]["unemp_rate_year"] = round(100 * unemp / lf, 1)
    last = next(r for r in la if r["cty"] == c and (r["year"], r["month"]) == latest)
    prof[c]["unemp_rate_latest"] = float(last["unemployment_rate"])

meta = {"bea_year": by, "saipe_year": sy, "laus_year": full, "laus_latest": "%s-%s" % latest,
        "laus_missing": sorted({"%s-%02d" % (y, m) for (c, y), v in months.items() for m in range(1, 13)
                                if c == "42079" and int(y) <= int(latest[0]) - 1 and "%02d" % m not in {r["month"] for r in v}})}
out = {"meta": meta, "counties": sorted(prof.values(), key=lambda p: p["county"])}
for p in out["counties"]:
    assert all(k in p for k in ("pop_2000", "pop_2010", "pop_2020", "pcpi", "poverty_pct", "median_hh_income", "unemp_rate_year")), p
json.dump(out, open("data/county_profile.json", "w"), indent=1)
with open("data/county_profile.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out["counties"][0]), lineterminator="\n")
    w.writeheader(); w.writerows(out["counties"])
print(meta)
print("region population 2000, 2010, 2020:", [sum(p["pop_%d" % y] for p in out["counties"]) for y in (2000, 2010, 2020)])
