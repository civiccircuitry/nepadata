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
NAV = [("index", "Home"), ("counties", "The ten counties"), ("jobs", "Jobs and pay"), ("datacenters", "Data centers"), ("datasets", "Datasets"),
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
    prof = json.load(open(os.path.join(ROOT, "data", "county_profile.json")))
    m, P = prof["meta"], {p["county"]: p for p in prof["counties"]}
    last = max(r["year"] for r in q)
    get = lambda c, y: next(r for r in q if r["county"] == c and r["year"] == y)
    people, work = [], []
    for f in sorted(counties, key=lambda f: f["properties"]["county"]):
        c = f["properties"]["county"]
        p, now, b = P[c], get(c, last), get(c, 2019)
        people.append({"county": esc(c), "land": f'{f["properties"]["land_sq_mi"]:,.0f}',
                       "munis": str(sum(1 for x in munis if x["properties"]["county"] == c)),
                       "p20": f'{p["pop_2020"]:,}', "c00": f'{(p["pop_2020"] - p["pop_2000"]) / p["pop_2000"]:+.1%}',
                       "c10": f'{(p["pop_2020"] - p["pop_2010"]) / p["pop_2010"]:+.1%}',
                       "dens": f'{p["pop_2020"] / f["properties"]["land_sq_mi"]:,.0f}'})
        work.append({"county": esc(c), "inc": f'${p["median_hh_income"]:,}', "pov": f'{p["poverty_pct"]:.1f}%',
                     "pcpi": f'${p["pcpi"]:,}', "ur": f'{p["unemp_rate_year"]:.1f}%', "url": f'{p["unemp_rate_latest"]:.1f}%',
                     "jobs": f'{now["jobs"]:,}', "c19": f'{(now["jobs"] - b["jobs"]) / b["jobs"]:+.1%}', "pay": f'${now["avg_annual_pay"]:,}'})
    t1 = table(people, [("county", "County"), ("land", "Land (sq mi)"), ("munis", "Municipalities"), ("p20", "People, 2020"),
                        ("c00", "Change since 2000"), ("c10", "Change since 2010"), ("dens", "People per sq mi")],
               nums=("land", "munis", "p20", "c00", "c10", "dens"))
    y, lm = m["laus_latest"].split("-")
    month = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][int(lm) - 1]
    t2 = table(work, [("county", "County"), ("inc", f'Median household income, {m["saipe_year"]}'), ("pov", f'Poverty rate, {m["saipe_year"]}'),
                      ("pcpi", f'Personal income per person, {m["bea_year"]}'), ("ur", f'Unemployment, {m["laus_year"]}'),
                      ("url", f"Unemployment, {month} {y}"), ("jobs", f"Jobs, {last}"), ("c19", "Jobs since 2019"), ("pay", f"Average pay, {last}")],
               nums=("inc", "pov", "pcpi", "ur", "url", "jobs", "c19", "pay"))
    return "<h2>People and land</h2>" + t1 + "<h2>Income, work and jobs</h2>" + t2


def inventory_table():
    rows = [{k: esc(v) for k, v in r.items()} | {"tier": f'<span class="tier">{esc(r["tier"])}</span>'} for r in read_csv("inventory.csv")]
    return table(rows, [("id", ""), ("dataset", "Dataset"), ("publisher", "Publisher"), ("span", "Years"),
                        ("geography", "Geography"), ("tier", "Tier"), ("note", "Notes")])


def trust_table():
    rows = [{k: esc(v) for k, v in r.items()} for r in read_csv("trust_status.csv")]
    return table(rows, [("dataset", "Dataset"), ("publisher", "Publisher"), ("status", "Status"), ("checked", "Last checked"), ("note", "What is known")])


def links(urls):
    out = []
    for u in urls.split():
        host = re.sub(r"^https://(www\.)?", "", u).split("/")[0]
        out.append(f'<a href="{esc(u)}">{esc(host)}</a>')
    return ", ".join(out)


def dc_data():
    return json.load(open(os.path.join(ROOT, "data", "data_centers.json")))


def dc_summary():
    rows = [{"place": f'{esc(r["municipality"])}, {esc(r["county"])}', "project": f'<a href="#{r["id"]}">{esc(r["project"])}</a>',
             "status": f'<span class="chip">{esc(r["status"])}</span>', "date": f'<span class="nowrap">{esc(r["latest_date"])}</span>'}
            for r in sorted(dc_data()["sites"], key=lambda r: r["latest_date"], reverse=True)]
    return table(rows, [("place", "Where"), ("project", "Site or proposal"), ("status", "Status"), ("date", "Latest action")])


def dc_list():
    out = []
    for r in dc_data()["sites"]:
        fields = [("Developer", r["developer"]), ("Scale", r["scale"]), ("Power", r["power"]), ("Status", r["status"]),
                  ("Latest action", r["latest_date"] + ": " + r["latest_action"]), ("How it was checked", r["checked"]),
                  ("Register rows", r["claims"])]
        dl = "".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in fields if v)
        dl += f"<dt>Sources</dt><dd>{links(r['sources'])}</dd>"
        out.append(f'<h3 id="{r["id"]}">{esc(r["municipality"])}, {esc(r["county"])} County: {esc(r["project"])}</h3>'
                   f'<dl class="card">{dl}</dl>')
    return "".join(out)


def dc_timeline():
    rows = [{"date": f'<span class="nowrap">{esc(r["date"])}</span>', "level": esc(r["level"]), "event": esc(r["event"]), "src": links(r["sources"])}
            for r in dc_data()["policy"]]
    return table(rows, [("date", "Date"), ("level", "Level"), ("event", "What happened"), ("src", "Source")])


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
         "county_table": county_table, "inventory_table": inventory_table, "trust_table": trust_table,
         "dc_map": lambda: '<div class="chart" data-chart="dcmap"></div>', "dc_summary": dc_summary, "dc_list": dc_list,
         "dc_timeline": dc_timeline}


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
open(os.path.join(OUT, "robots.txt"), "w").write("User-agent: *\nAllow: /\n")
print("built", len(NAV), "pages into docs/")
