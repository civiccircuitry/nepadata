"""The data center tracker: checks the hand compiled records in records/ and writes the site's copies to data/.

records/data_centers.csv holds one row per site or proposal, records/data_center_policy.csv one row per state,
county or municipal action. Each row names its claim rows in the project's claim register and its sources. This
script checks that every place matches a municipality on the base map, that every date, claim number and source
address is well formed, and that the text is plain ASCII; then it writes data/data_centers.json (with each site's
map identifier) and copies both CSVs to data/ for download.

Run from the repository root, after pipeline/base_map.py:  python3 pipeline/data_centers.py
"""
import csv
import json
import re
import shutil

sites = list(csv.DictReader(open("records/data_centers.csv", encoding="utf-8")))
policy = list(csv.DictReader(open("records/data_center_policy.csv", encoding="utf-8")))
munis = json.load(open("data/municipalities.json"))["features"]
geoid = {(f["properties"]["name"], f["properties"]["county"]): f["properties"]["geoid"] for f in munis}

DATE = re.compile(r"^\d{4}-\d{2}(-\d{2})?$")
CLAIM = re.compile(r"^CL-\d{4}(; CL-\d{4})*$")
for name in ("records/data_centers.csv", "records/data_center_policy.csv"):
    raw = open(name, "rb").read()
    assert all(b < 128 for b in raw), name + " has a character beyond ASCII"
ids = set()
for r in sites:
    assert r["id"] not in ids, "duplicate id " + r["id"]
    ids.add(r["id"])
    key = (r["municipality"], r["county"])
    assert key in geoid, "not on the base map: %s, %s" % key
    r["geoid"] = geoid[key]
    assert DATE.match(r["latest_date"]), r["id"] + " date"
    assert CLAIM.match(r["claims"]), r["id"] + " claims"
    assert r["sources"] and all(u.startswith("https://") for u in r["sources"].split()), r["id"] + " sources"
    assert r["checked"].startswith(("verified", "unverified")), r["id"] + " checked"
for r in policy:
    assert DATE.match(r["date"]), r["date"]
    assert CLAIM.match(r["claims"]), r["claims"]
    assert r["level"] in ("state", "county", "municipal"), r["level"]
    assert all(u.startswith("https://") for u in r["sources"].split()), r["sources"]
policy.sort(key=lambda r: r["date"])

json.dump({"sites": sites, "policy": policy}, open("data/data_centers.json", "w"), indent=1)
shutil.copy("records/data_centers.csv", "data/data_centers.csv")
shutil.copy("records/data_center_policy.csv", "data/data_center_policy.csv")
places = sorted(set((r["municipality"], r["county"]) for r in sites))
print(len(sites), "entries in", len(places), "municipalities |", len(policy), "policy actions")
