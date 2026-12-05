"""Base map for nepadata: the ten counties and their municipalities, from the Census Bureau's 2020 TIGER/Line
county subdivisions for Pennsylvania (tl_2020_42_cousub.zip, held on Drive in 02_RESEARCH > regional indicators >
zones). Counties are the union of their subdivisions. Shapes are simplified for the web and written as GeoJSON in
WGS84.

Run from the repository root:  python3 pipeline/base_map.py RAW_DIR
"""
import json
import sys

import geopandas as gpd

RAW = sys.argv[1] if len(sys.argv) > 1 else "raw"
COUNTIES = {"025": "Carbon", "037": "Columbia", "069": "Lackawanna", "079": "Luzerne", "089": "Monroe",
            "103": "Pike", "107": "Schuylkill", "115": "Susquehanna", "127": "Wayne", "131": "Wyoming"}

g = gpd.read_file("zip://" + RAW + "/tl_2020_42_cousub.zip")
g = g[g["COUNTYFP"].isin(COUNTIES)].copy()
g = g[g["ALAND"] > 0]                                    # drop water-only subdivisions, if any
g["county"] = g["COUNTYFP"].map(COUNTIES)
g["cty"] = "42" + g["COUNTYFP"]
g["geoid"] = g["GEOID"]
g["name"] = g["NAMELSAD"]
g["land_sq_mi"] = (g["ALAND"] / 2589988.11).round(2)
g = g.to_crs(4326)

munis = g[["geoid", "name", "county", "cty", "land_sq_mi", "geometry"]].copy()
munis["geometry"] = munis.geometry.simplify(0.0008, preserve_topology=True)
counties = g.dissolve(by="cty", aggfunc={"county": "first", "land_sq_mi": "sum"}).reset_index()
counties["geometry"] = counties.geometry.simplify(0.0015, preserve_topology=True)
counties["land_sq_mi"] = counties["land_sq_mi"].round(1)

for gdf, name in ((munis, "municipalities"), (counties, "counties")):
    gj = json.loads(gdf.to_json(drop_id=True))
    for f in gj["features"]:                                # round coordinates to about 10 meters
        def rnd(c):
            return [rnd(x) for x in c] if isinstance(c[0], list) else [round(c[0], 4), round(c[1], 4)]
        f["geometry"]["coordinates"] = rnd(f["geometry"]["coordinates"])
    open("data/%s.json" % name, "w").write(json.dumps(gj, separators=(",", ":")))

assert len(counties) == 10, len(counties)
print("counties", len(counties), "| municipalities", len(munis), "|",
      dict(munis.groupby("county").size()))
