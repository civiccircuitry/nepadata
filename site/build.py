"""Builds the NEPA Data site into docs/, which GitHub Pages serves. Pages are Markdown in site/content; tables are
made here from the files in data/, and charts are drawn in the browser by site/static/js/charts.js.

Run from the repository root:  python3 site/build.py
"""
import csv
import html
import json
import os
import re
import shutil

import markdown

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE, OUT = os.path.join(ROOT, "site"), os.path.join(ROOT, "docs")
NAV = [("index", "Home"), ("counties", "The ten counties"), ("jobs", "Jobs and pay"), ("datasets", "Datasets"),
       ("trust", "Can the data be trusted?"), ("about", "About and license")]
FOOT = ("NEPA Data: open data for Northeastern Pennsylvania. Text and processed data under CC BY 4.0; code under the "
        "MIT License. Every figure names its source. <a href=\"https://github.com/civiccircuitry/nepadata\">Source and history</a>.")
esc = html.escape


def read_csv(name):
    return list(csv.DictReader(open(os.path.join(ROOT, "data", name), encoding="utf-8")))


def table(rows, cols, nums=()):
    head = "".join(f'<th class="{"num" if c in nums else ""}">{esc(label)}</th>' for c, label in cols)
    body = "".join("<tr>" + "".join(f'<td class="{"num" if c in nums else ""}">{r[c]}</td>' for c, _ in cols) + "</tr>" for r in rows)
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def county_table():
    counties = json.load(open(os.path.join(ROOT, "data", "counties.json")))["features"]
    munis = json.load(open(os.path.join(ROOT, "data", "municipalities.json")))["features"]
    q = json.load(open(os.path.join(ROOT, "data", "qcew_county.json")))
    last = max(r["year"] for r in q)
    get = lambda c, y: next(r for r in q if r["county"] == c and r["year"] == y)
    rows = []
    for f in sorted(counties, key=lambda f: f["properties"]["county"]):
        c = f["properties"]["county"]
        now, a, b = get(c, last), get(c, 1990), get(c, 2019)
        rows.append({"county": esc(c), "land": f'{f["properties"]["land_sq_mi"]:,.0f}',
                     "munis": str(sum(1 for m in munis if m["properties"]["county"] == c)),
                     "jobs": f'{now["jobs"]:,}', "c90": f'{(now["jobs"] - a["jobs"]) / a["jobs"]:+.1%}',
                     "c19": f'{(now["jobs"] - b["jobs"]) / b["jobs"]:+.1%}', "pay": f'${now["avg_annual_pay"]:,}'})
    return table(rows, [("county", "County"), ("land", "Land (sq mi)"), ("munis", "Municipalities"), ("jobs", f"Jobs, {last}"),
                        ("c90", "Change since 1990"), ("c19", "Change since 2019"), ("pay", f"Average pay, {last}")],
                 nums=("land", "munis", "jobs", "c90", "c19", "pay"))


def inventory_table():
    rows = [{k: esc(v) for k, v in r.items()} | {"tier": f'<span class="tier">{esc(r["tier"])}</span>'} for r in read_csv("inventory.csv")]
    return table(rows, [("id", ""), ("dataset", "Dataset"), ("publisher", "Publisher"), ("span", "Years"),
                        ("geography", "Geography"), ("tier", "Tier"), ("note", "Notes")])


def trust_table():
    rows = [{k: esc(v) for k, v in r.items()} for r in read_csv("trust_status.csv")]
    return table(rows, [("dataset", "Dataset"), ("publisher", "Publisher"), ("status", "Status"), ("checked", "Last checked"), ("note", "What is known")])


def card(name):
    items = []
    for line in open(os.path.join(ROOT, "cards", name + ".md"), encoding="utf-8"):
        if ":" in line:
            k, v = line.split(":", 1)
            v = esc(v.strip())
            if k.strip() == "Download":
                v = "; ".join(f'<a href="{p.strip()}">{p.strip().split("/")[-1]}</a>' for p in html.unescape(v).split(";"))
            items.append(f"<dt>{esc(k.strip())}</dt><dd>{v}</dd>")
    return '<dl class="card">' + "".join(items) + "</dl>"


SHORT = {"map": lambda: '<div class="chart" data-chart="map"></div>', "jobs_charts": lambda: '<div class="chart" data-chart="jobs"></div>',
         "county_table": county_table, "inventory_table": inventory_table, "trust_table": trust_table}


def render(text):
    def sub(m):
        key = m.group(1)
        return card(key[5:]) if key.startswith("card:") else SHORT[key]()
    blocks = {}
    def hold(m):
        k = "@@BLOCK%d@@" % len(blocks)
        blocks[k] = sub(m)
        return "\n\n" + k + "\n\n"
    text = re.sub(r"\{\{([a-z_:]+)\}\}", hold, text)
    out = markdown.markdown(text, extensions=["tables"])
    for k, v in blocks.items():
        out = out.replace("<p>%s</p>" % k, v).replace(k, v)
    return out


if os.path.isdir(OUT):
    shutil.rmtree(OUT)
os.makedirs(OUT)
shutil.copytree(os.path.join(SITE, "static"), os.path.join(OUT, "static"))
shutil.copytree(os.path.join(ROOT, "data"), os.path.join(OUT, "data"))
for slug, _ in NAV:
    raw = open(os.path.join(SITE, "content", slug + ".md"), encoding="utf-8").read()
    meta, body = raw.split("\n---\n", 1)
    title = meta.split("title:", 1)[1].strip()
    nav = "".join(f'<a href="{s}.html" class="{"on" if s == slug else ""}">{esc(n)}</a>' for s, n in NAV[1:])
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}{"" if slug == "index" else " | NEPA Data"}</title>
<meta name="description" content="Open data, maps and plain readings for the ten counties of Northeastern Pennsylvania.">
<link rel="stylesheet" href="static/css/site.css"></head>
<body><header class="site"><div class="inner"><a class="brand" href="index.html">NEPA Data</a><nav>{nav}</nav></div></header>
<main>{render(body)}</main>
<footer class="site"><div class="inner">{FOOT}</div></footer>
<script src="static/vendor/d3.min.js"></script><script src="static/vendor/plot.umd.min.js"></script><script src="static/js/charts.js"></script>
</body></html>"""
    open(os.path.join(OUT, slug + ".html"), "w", encoding="utf-8").write(page)
open(os.path.join(OUT, ".nojekyll"), "w").write("")
open(os.path.join(OUT, "CNAME"), "w").write("nepadata.com\n")
print("built", len(NAV), "pages into docs/")
