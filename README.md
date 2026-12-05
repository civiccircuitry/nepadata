# NEPA Data

Open data, maps and plain readings for the ten counties of Northeastern Pennsylvania: Carbon, Columbia, Lackawanna, Luzerne, Monroe, Pike, Schuylkill, Susquehanna, Wayne and Wyoming. The site is served at nepadata.com from the `docs/` folder of this repository.

## How it is built

1. `raw/` holds the original files, unchanged, each listed with its fingerprint (SHA256), size, date and source in `raw/raw_manifest.csv`.
2. `pipeline/` holds the scripts that turn the raw files into the tables and map files in `data/`. Every number on the site comes from one of them; nothing is typed in by hand.
3. `cards/` holds a data card for each dataset: publisher, years, geography, processing, known limits, license and trust note.
4. `site/` holds the pages (`site/content`, in Markdown), the styles and chart code (`site/static`) and `site/build.py`, which writes the finished site to `docs/`.

To rebuild everything from the raw files:

```
pip install geopandas pyogrio markdown
python3 pipeline/raw_manifest.py
python3 pipeline/base_map.py raw
python3 pipeline/qcew_county.py raw
python3 pipeline/county_profile.py raw
python3 pipeline/real_pay.py raw
python3 pipeline/trust_status.py
python3 site/build.py
```

## License

1. The text and the processed data are under the Creative Commons Attribution 4.0 International license (see `LICENSE-CONTENT.md`).
2. The code is under the MIT License (see `LICENSE`).
3. The original data keeps its publisher's terms, named on each card. The sources here so far, the Census Bureau, the Bureau of Labor Statistics and the Bureau of Economic Analysis, publish works of the U.S. government.
4. The vendored libraries in `site/static/vendor` (D3 and Observable Plot) keep their own ISC licenses, included beside them.
