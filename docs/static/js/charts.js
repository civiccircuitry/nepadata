// Charts for NEPA Data: each element with data-chart="..." is drawn from the files in data/.
const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();

async function drawMap(el) {
  const [counties, munis] = await Promise.all([d3.json("data/counties.json"), d3.json("data/municipalities.json")]);
  const width = Math.min(el.clientWidth || 900, 900);
  el.append(Plot.plot({
    width, height: Math.round(width * 0.62),
    projection: {type: "mercator", domain: counties},
    marks: [
      Plot.geo(munis, {fill: css("--alt"), stroke: css("--faint"), strokeWidth: 0.6}),
      Plot.geo(counties, {stroke: css("--fg"), strokeWidth: 1.4}),
      Plot.tip(munis.features, Plot.pointer(Plot.geoCentroid({title: (d) => `${d.properties.name}\n${d.properties.county} County\n${d.properties.land_sq_mi} square miles of land`}))),
      Plot.text(counties.features, Plot.geoCentroid({text: (d) => d.properties.county, fontWeight: "bold", fontSize: 12,
        fill: css("--fg"), stroke: css("--bg"), strokeWidth: 4}))
    ]
  }));
  const n = document.createElement("p");
  n.className = "note";
  n.textContent = `The region's ${munis.features.length} municipalities, from the Census Bureau's 2020 boundaries. Point at a place for its name.`;
  el.append(n);
}

async function drawJobs(el) {
  const real = await d3.json("data/qcew_real.json");
  const q = real.rows;
  const base = real.base_year;
  const names = Array.from(new Set(q.map((d) => d.county))).sort();
  const region = d3.rollups(q, (v) => ({jobs: d3.sum(v, (d) => d.jobs), wages: d3.sum(v, (d) => d.total_wages),
      real: v.every((d) => d.real_avg_annual_pay != null) ? d3.sum(v, (d) => d.real_avg_annual_pay * d.jobs) : null}), (d) => d.year)
    .map(([year, v]) => ({year, jobs: v.jobs, avg_annual_pay: Math.round(v.wages / v.jobs),
      real_avg_annual_pay: v.real == null ? null : Math.round(v.real / v.jobs)})).sort((a, b) => a.year - b.year);
  const ctl = document.createElement("div");
  ctl.className = "controls";
  ctl.innerHTML = `<label>Show <select>${["All ten, as a region", ...names].map((n) => `<option>${n}</option>`).join("")}</select></label>`;
  const two = document.createElement("div");
  const byCounty = document.createElement("div");
  el.append(ctl, two, byCounty);
  const width = () => Math.min(el.clientWidth || 900, 900);
  const render = () => {
    const pick = ctl.querySelector("select").value;
    const s = pick.startsWith("All") ? region : q.filter((d) => d.county === pick);
    two.replaceChildren(
      Plot.plot({title: `Jobs, annual average: ${pick}`, width: width(), height: 260, y: {grid: true, zero: true, tickFormat: "s", label: null},
        x: {tickFormat: "d", label: null}, marks: [Plot.lineY(s, {x: "year", y: "jobs", stroke: css("--accent"), strokeWidth: 2, tip: true}), Plot.ruleY([0])]}),
      Plot.plot({title: `Average annual pay: ${pick}`, subtitle: `Solid: in ${base} dollars, adjusted for Northeast prices. Dashed: in the dollars of each year.`,
        width: width(), height: 280, y: {grid: true, zero: true, tickFormat: "$s", label: null}, x: {tickFormat: "d", label: null},
        marks: [Plot.lineY(s, {x: "year", y: "avg_annual_pay", stroke: css("--muted"), strokeDasharray: "4,3", tip: true}),
                Plot.lineY(s.filter((d) => d.real_avg_annual_pay != null), {x: "year", y: "real_avg_annual_pay", stroke: css("--accent"), strokeWidth: 2, tip: true}),
                Plot.ruleY([0])]})
    );
  };
  ctl.querySelector("select").addEventListener("change", render);
  render();
  byCounty.append(Plot.plot({title: "Jobs by county, 1990 to 2025", width: width(), height: 360, color: {legend: true},
    y: {grid: true, tickFormat: "s", label: null}, x: {tickFormat: "d", label: null},
    marks: [Plot.lineY(q, {x: "year", y: "jobs", stroke: "county", tip: true})]}));
  const dl = document.createElement("p");
  dl.innerHTML = `<a href="data/qcew_county.csv">Download the series (CSV)</a>`;
  el.append(dl);
}

async function drawDataCenters(el) {
  const [counties, munis, dc] = await Promise.all([d3.json("data/counties.json"), d3.json("data/municipalities.json"),
    d3.json("data/data_centers.json")]);
  const by = d3.group(dc.sites, (d) => d.geoid);
  const hit = {type: "FeatureCollection", features: munis.features.filter((f) => by.has(f.properties.geoid))};
  const width = Math.min(el.clientWidth || 900, 900);
  el.append(Plot.plot({
    width, height: Math.round(width * 0.62),
    projection: {type: "mercator", domain: counties},
    marks: [
      Plot.geo(munis, {fill: css("--alt"), stroke: css("--faint"), strokeWidth: 0.6}),
      Plot.geo(hit, {fill: css("--accent"), fillOpacity: 0.75, stroke: css("--fg"), strokeWidth: 0.8}),
      Plot.geo(counties, {stroke: css("--fg"), strokeWidth: 1.4}),
      Plot.tip(hit.features, Plot.pointer(Plot.geoCentroid({title: (d) => `${d.properties.name}, ${d.properties.county} County\n` +
        by.get(d.properties.geoid).map((s) => `${s.project}: ${s.status}`).join("\n")}))),
      Plot.text(counties.features, Plot.geoCentroid({text: (d) => d.properties.county, fontWeight: "bold", fontSize: 12,
        fill: css("--fg"), stroke: css("--bg"), strokeWidth: 4}))
    ]
  }));
  const n = document.createElement("p");
  n.className = "note";
  n.textContent = `Shaded: the ${hit.features.length} municipalities with an entry below. Point at one for its entries. A municipality left blank may still have a proposal this tracker has not recorded.`;
  el.append(n);
}

const DRAW = {map: drawMap, jobs: drawJobs, dcmap: drawDataCenters};
for (const el of document.querySelectorAll("[data-chart]")) {
  const f = DRAW[el.dataset.chart];
  if (f) f(el).catch((e) => { el.textContent = "This chart could not load: " + e.message; });
}
