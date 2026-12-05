"""raw/raw_manifest.csv: every original file in raw/, with its size, SHA256 fingerprint, where it is held on Drive,
the date it was taken there, its publisher and its source. Fails if a file in raw/ is not described here, or a
described file is missing. Run from the repository root:  python3 pipeline/raw_manifest.py
"""
import csv
import hashlib
import os

RI = "02_RESEARCH > regional indicators > "
SRC = {
 "tl_2020_42_cousub.zip": (RI + "zones", "2026-11-02", "U.S. Census Bureau, TIGER/Line 2020, county subdivisions, Pennsylvania",
                           "https://www2.census.gov/geo/tiger/TIGER2020/COUSUB/tl_2020_42_cousub.zip (the standard address, supplied; not fetched again here)"),
 "QCEW_NEPA_county_totals_1990_2014.csv": (RI + "qcew", "2026-09-04", "U.S. Bureau of Labor Statistics, QCEW annual averages, county totals", "extracted from the BLS QCEW annual files in the September 2026 data pull"),
 "QCEW_NEPA_county_totals_2015_2024.csv": (RI + "qcew", "2026-09-04", "U.S. Bureau of Labor Statistics, QCEW annual averages, county totals", "as above"),
 "QCEW_NEPA_county_totals_2025.csv": (RI + "qcew", "2026-09-04", "U.S. Bureau of Labor Statistics, QCEW annual averages, county totals", "as above"),
 "CPI_U_annual_1969_2026.csv": (RI + "cpi", "2026-09-04", "U.S. Bureau of Labor Statistics, CPI-U annual averages, national and Northeast", "extracted from the BLS CPI series in the September 2026 data pull"),
 "BLS_LAUS_LaborForce_2026.csv": (RI + "bls_laus", "2026-09-03", "U.S. Bureau of Labor Statistics, Local Area Unemployment Statistics, county, monthly", "extracted from the BLS LAUS series in the September 2026 data pull"),
 "BEA_County_Economic_Data_Complete.csv": (RI + "bea", "2026-08-22", "U.S. Bureau of Economic Analysis, regional economic accounts, county", "the August 2026 data pull, kept unchanged as the source file"),
 "SAIPE_All_Counties_1989_2024.csv": (RI + "saipe", "2026-09-04", "U.S. Census Bureau, Small Area Income and Poverty Estimates, county", "the August 2026 data pull (created 2026-08-22); on 2026-09-04 a cty key column was added, the values unchanged (Data_Layer_Complete_Status_2026_09_04)"),
 "Census_2000_NEPA_P001.csv": ("02_RESEARCH > NEPA_Longitudinal_Stats > Decennial_Census", "2026-08-25", "U.S. Census Bureau, Census 2000, table P001", "Census Bureau data API, August 2026"),
 "Census_2010_NEPA_P1.csv": ("02_RESEARCH > NEPA_Longitudinal_Stats > Decennial_Census", "2026-08-25", "U.S. Census Bureau, Census 2010, table P001", "Census Bureau data API, August 2026"),
 "Census_2020_NEPA_P1.csv": ("02_RESEARCH > NEPA_Longitudinal_Stats > Decennial_Census", "2026-08-25", "U.S. Census Bureau, Census 2020 redistricting data, table P1", "Census Bureau data API, August 2026"),
}
files = sorted(f for f in os.listdir("raw") if f != "raw_manifest.csv")
assert set(files) == set(SRC), (set(files) ^ set(SRC))
with open("raw/raw_manifest.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["file", "bytes", "sha256", "held_on_drive_in", "drive_date", "publisher", "source"])
    for name in files:
        b = open("raw/" + name, "rb").read()
        w.writerow([name, len(b), hashlib.sha256(b).hexdigest(), *SRC[name]])
print(len(files), "raw files described")
