# %% [markdown]
# # 07 · Report builder
#
# Assemble the findings into `outputs/report.md` and a self-contained
# `outputs/report.html` (maps embedded as data URIs) for publishing.

# %%
import sys, pathlib, base64, json
_ROOT = pathlib.Path.cwd()
_ROOT = _ROOT if (_ROOT / "src").exists() else _ROOT.parent
sys.path.insert(0, str(_ROOT / "src"))

import geopandas as gpd
import numpy as np
import pandas as pd
from sofia_access import config

df = gpd.read_file(config.NEIGH_METRICS)
pop = df[df["T"] > 5].copy()
big = pop[pop["T"] > 500].copy()

# %% [markdown]
# ## Headline numbers

# %%
def wcov(s):
    return (df[f"cov_{s}"] * df["T"]).sum() / df["T"].sum()

stats = {
    "population": df["T"].sum(),
    "neighbourhoods": len(df),
    "populated": int((df["T"] > 5).sum()),
    "services": int(df[[f"n_{s}" for s in config.SERVICE_TYPES]].sum().sum()),
    "vuln_n": int(df["vulnerable_underserved"].sum()),
    "vuln_pop": df.loc[df["vulnerable_underserved"] == 1, "T"].sum(),
    "share_old": (pop["share_65plus"] * pop["T"]).sum() / pop["T"].sum(),
    "share_young": (pop["share_u15"] * pop["T"]).sum() / pop["T"].sum(),
}
cov = {s: wcov(s) for s in config.SERVICE_TYPES}
counts = {s: int(df[f"n_{s}"].sum()) for s in config.SERVICE_TYPES}
top = pop.sort_values("access_index", ascending=False).head(8)
bottom = big.sort_values("access_index").head(8)
print(stats); print(cov)

# %% [markdown]
# ## Markdown report

# %%
def clean(n):
    return str(n).replace("ЖК.", "zh.k.").strip()

md = [f"""# Sofia — Access to Basic Services

**Population analysed:** {stats['population']:,.0f} across {stats['neighbourhoods']} neighbourhoods
({stats['populated']} populated) · **Services mapped:** {stats['services']:,} · Source: OpenStreetMap + Census-2021 1 km grid.

## Headline

Access to everyday services in Sofia is sharply centre-weighted. City-wide, roughly four in
five residents live within a 10-minute walk of a supermarket ({cov['supermarket']:.0%}),
pharmacy ({cov['pharmacy']:.0%}), kindergarten ({cov['kindergarten']:.0%}) or school
({cov['school']:.0%}) — but only {cov['hospital']:.0%} for hospitals and {cov['police']:.0%}
for police. {stats['vuln_n']} neighbourhoods (~{stats['vuln_pop']:,.0f} residents) are both
**below-median access and above-median child/elderly share**.

## Walking coverage (share of residents within ~800 m / 10-min walk)

| Service | Facilities | Walk coverage |
|---|--:|--:|
"""]
for s in config.SERVICE_TYPES:
    md.append(f"| {config.SERVICE_TYPES[s]['label']} | {counts[s]} | {cov[s]:.0%} |\n")

md.append("\n## Best-served neighbourhoods\n\n| Neighbourhood | Population | Access index |\n|---|--:|--:|\n")
for _, r in top.iterrows():
    md.append(f"| {clean(r['kvname'])} | {r['T']:,.0f} | {r['access_index']:.0f} |\n")
md.append("\n## Least-served (population > 500)\n\n| Neighbourhood | Population | Access index |\n|---|--:|--:|\n")
for _, r in bottom.iterrows():
    md.append(f"| {clean(r['kvname'])} | {r['T']:,.0f} | {r['access_index']:.0f} |\n")

(config.OUTPUTS / "report.md").write_text("".join(md))
print("wrote report.md")

# %% [markdown]
# ## HTML report (self-contained)

# %%
def img(name):
    p = config.MAPS / "web" / f"{name}.jpg"
    b64 = base64.b64encode(p.read_bytes()).decode()
    return f"data:image/jpeg;base64,{b64}"

def rows(dfx):
    return "".join(
        f"<tr><td>{clean(r['kvname'])}</td><td class='num'>{r['T']:,.0f}</td>"
        f"<td class='num'>{r['access_index']:.0f}</td></tr>"
        for _, r in dfx.iterrows())

cov_rows = "".join(
    f"<tr><td>{config.SERVICE_TYPES[s]['label']}</td><td class='num'>{counts[s]}</td>"
    f"<td class='num'>{cov[s]*100:.0f}%</td>"
    f"<td class='barcell'><span class='bar' style='width:{cov[s]*100:.0f}%'></span></td></tr>"
    for s in config.SERVICE_TYPES)

HTML = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sofia Service Access</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,600;9..144,900&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{{
  --ground:#f4f7f4; --panel:#ffffff; --ink:#15201b; --muted:#5c6b64;
  --line:#dbe3dd; --accent:#2f7d5b; --accent-soft:#e4efe9; --warm:#c15a39; --gold:#b9822c;
}}
@media (prefers-color-scheme: dark){{ :root:not([data-theme="light"]){{
  --ground:#0e1411; --panel:#161e1a; --ink:#e7ede9; --muted:#9aa8a1;
  --line:#26302a; --accent:#54b487; --accent-soft:#1b2b24; --warm:#e07d59; --gold:#d3a24c;
}}}}
:root[data-theme="dark"]{{
  --ground:#0e1411; --panel:#161e1a; --ink:#e7ede9; --muted:#9aa8a1;
  --line:#26302a; --accent:#54b487; --accent-soft:#1b2b24; --warm:#e07d59; --gold:#d3a24c;
}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--ground);color:var(--ink);
  font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.6;
  -webkit-font-smoothing:antialiased;}}
.wrap{{max-width:960px;margin:0 auto;padding:0 24px}}
.measure{{max-width:680px}}
.eyebrow{{font-family:"IBM Plex Mono",monospace;font-size:12px;letter-spacing:.14em;
  text-transform:uppercase;color:var(--accent);margin:0 0 10px}}
h1{{font-family:"Fraunces",serif;font-weight:900;font-size:clamp(38px,7vw,72px);
  line-height:1.02;letter-spacing:-.02em;margin:0 0 18px;text-wrap:balance}}
h2{{font-family:"Fraunces",serif;font-weight:600;font-size:clamp(24px,3.4vw,34px);
  letter-spacing:-.01em;margin:0 0 14px;text-wrap:balance}}
h3{{font-family:"IBM Plex Sans";font-weight:600;font-size:15px;margin:0 0 6px}}
p{{margin:0 0 16px}}
a{{color:var(--accent)}}
header{{border-bottom:1px solid var(--line);padding:72px 0 40px;margin-bottom:8px;
  background:linear-gradient(180deg,var(--accent-soft),transparent)}}
.lead{{font-size:20px;color:var(--ink)}}
.dateline{{font-family:"IBM Plex Mono",monospace;font-size:12.5px;color:var(--muted);
  margin-top:22px;display:flex;flex-wrap:wrap;gap:18px}}
section{{padding:44px 0;border-bottom:1px solid var(--line)}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:1px;
  background:var(--line);border:1px solid var(--line);border-radius:12px;overflow:hidden;margin:8px 0 4px}}
.kpi{{background:var(--panel);padding:20px 18px}}
.kpi .v{{font-family:"Fraunces",serif;font-weight:900;font-size:34px;line-height:1;
  letter-spacing:-.02em;font-variant-numeric:tabular-nums}}
.kpi .l{{font-family:"IBM Plex Mono",monospace;font-size:11px;letter-spacing:.08em;
  text-transform:uppercase;color:var(--muted);margin-top:8px}}
figure{{margin:24px 0 8px}}
figure img{{width:100%;border:1px solid var(--line);border-radius:12px;display:block;background:var(--panel)}}
figcaption{{font-family:"IBM Plex Mono",monospace;font-size:12px;color:var(--muted);
  margin-top:10px;text-wrap:balance}}
table{{width:100%;border-collapse:collapse;font-size:14.5px;margin:10px 0}}
th,td{{text-align:left;padding:9px 12px;border-bottom:1px solid var(--line)}}
th{{font-family:"IBM Plex Mono",monospace;font-size:11px;letter-spacing:.06em;
  text-transform:uppercase;color:var(--muted);font-weight:500}}
td.num{{text-align:right;font-variant-numeric:tabular-nums;font-family:"IBM Plex Mono",monospace}}
.barcell{{width:34%}}
.bar{{display:block;height:9px;border-radius:5px;background:var(--accent)}}
.grid2{{display:grid;grid-template-columns:1fr 1fr;gap:32px}}
@media(max-width:720px){{.grid2{{grid-template-columns:1fr}}}}
.callout{{background:var(--accent-soft);border-left:3px solid var(--accent);
  padding:16px 20px;border-radius:0 10px 10px 0;margin:16px 0}}
ul{{padding-left:20px;margin:0 0 16px}}
li{{margin:6px 0}}
.rec{{border:1px solid var(--line);border-radius:12px;padding:20px;background:var(--panel)}}
.recgrid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px}}
.tag{{font-family:"IBM Plex Mono",monospace;font-size:11px;color:var(--warm);
  text-transform:uppercase;letter-spacing:.06em}}
footer{{padding:40px 0 80px;color:var(--muted);font-size:13px}}
code{{font-family:"IBM Plex Mono",monospace;font-size:.9em;background:var(--accent-soft);
  padding:1px 6px;border-radius:4px}}
</style></head>
<body>
<header><div class="wrap measure">
  <p class="eyebrow">Urban accessibility · Столична община</p>
  <h1>Access to basic services across Sofia's neighbourhoods</h1>
  <p class="lead">Where can residents reach a hospital, school, kindergarten, police station,
  supermarket or pharmacy on foot — and where do the gaps fall on the people least able to travel?</p>
  <div class="dateline">
    <span>{stats['population']:,.0f} residents</span>
    <span>{stats['neighbourhoods']} neighbourhoods</span>
    <span>{stats['services']:,} services</span>
    <span>OSM · Census 2021</span>
  </div>
</div></header>

<div class="wrap">

<section><div class="measure">
  <h2>The shape of the finding</h2>
  <p>Sofia is a <strong>15-minute city at its core and a service desert at its edge</strong>.
  Density of shops, clinics and schools falls off steeply from the centre and the socialist-era
  housing estates (<em>zh.k.</em>) outward toward the villa-zones and villages of Stolichna
  Obshtina. The composite index below blends walking access to all six services into a single
  0–100 score per neighbourhood.</p>
</div>
  <div class="kpis">
    <div class="kpi"><div class="v">{cov['supermarket']*100:.0f}%</div><div class="l">walk to a supermarket</div></div>
    <div class="kpi"><div class="v">{cov['pharmacy']*100:.0f}%</div><div class="l">walk to a pharmacy</div></div>
    <div class="kpi"><div class="v">{cov['hospital']*100:.0f}%</div><div class="l">walk to a hospital</div></div>
    <div class="kpi"><div class="v">{stats['vuln_n']}</div><div class="l">vulnerable + underserved</div></div>
  </div>
</section>

<section>
  <div class="measure"><p class="eyebrow">Composite index</p>
  <h2>One score per neighbourhood</h2>
  <p>Each service's walking coverage is scaled across neighbourhoods and averaged. Deep green marks
  a full basket of services within a 10-minute walk; red marks near-zero pedestrian access.</p></div>
  <figure><img alt="Choropleth of the composite access index" src="{img('02_access_index')}">
  <figcaption>Composite access index (0–100). Green = well-served central estates; red = peripheral villa-zones and villages.</figcaption></figure>
</section>

<section>
  <div class="measure"><p class="eyebrow">Walking coverage</p>
  <h2>Not all services are equal</h2>
  <p>Daily-need services — supermarkets, pharmacies, kindergartens, schools — reach ~75–83% of
  residents on foot. Higher-order services concentrate far more: hospitals reach a third, police
  under a third. That is the expected hierarchy, but it sets where the periphery is most exposed.</p></div>
  <div class="grid2">
    <table>
      <thead><tr><th>Service</th><th>Count</th><th>Coverage</th><th></th></tr></thead>
      <tbody>{cov_rows}</tbody>
    </table>
    <div>
      <figure style="margin-top:0"><img alt="Small-multiple maps of walking coverage by service" src="{img('03_walking_coverage')}">
      <figcaption>Share of each neighbourhood's residents within ~10-min walk, by service.</figcaption></figure>
    </div>
  </div>
</section>

<section>
  <div class="measure"><p class="eyebrow">Equity lens</p>
  <h2>Where the gap meets the vulnerable</h2>
  <p>Access alone understates the problem. Overlaying age structure — children under 15 and adults
  over 65, who depend most on nearby services — isolates <strong>{stats['vuln_n']} neighbourhoods,
  about {stats['vuln_pop']:,.0f} residents</strong>, that combine below-median access with an
  above-median share of dependents. City-wide {stats['share_old']*100:.0f}% of residents are 65+
  and {stats['share_young']*100:.0f}% are under 15.</p></div>
  <div class="grid2">
    <figure style="margin-top:0"><img alt="Map of vulnerable and underserved neighbourhoods" src="{img('05_vulnerable_underserved')}">
    <figcaption>Below-median access <em>and</em> above-median child/elderly share.</figcaption></figure>
    <figure style="margin-top:0"><img alt="LISA hotspot clusters of the access index" src="{img('06_lisa_clusters')}">
    <figcaption>Local Moran's I clusters. Blue = statistically significant service deserts; red = well-served cores.</figcaption></figure>
  </div>
</section>

<section>
  <div class="grid2">
    <div><h3>Best-served</h3>
      <table><thead><tr><th>Neighbourhood</th><th>Pop.</th><th>Index</th></tr></thead>
      <tbody>{rows(top)}</tbody></table></div>
    <div><h3>Least-served (pop &gt; 500)</h3>
      <table><thead><tr><th>Neighbourhood</th><th>Pop.</th><th>Index</th></tr></thead>
      <tbody>{rows(bottom)}</tbody></table></div>
  </div>
</section>

<section>
  <div class="measure"><p class="eyebrow">What we'd do next</p>
  <h2>Recommendations & further analytics</h2></div>
  <div class="recgrid">
    <div class="rec"><span class="tag">Siting</span><h3>Target the {stats['vuln_n']} flagged areas</h3>
      <p>Prioritise pharmacies and primary care in high-elderly peripheral zones (Simeonovo,
      Bankya villa-belts, Kokalyane) where a 65+ population sits beyond any walkable service.</p></div>
    <div class="rec"><span class="tag">Method+</span><h3>Gravity / 2SFCA access</h3>
      <p>Move beyond nearest-facility to a two-step floating catchment that also accounts for
      facility capacity and competition — sharper than binary coverage.</p></div>
    <div class="rec"><span class="tag">Method+</span><h3>Transit-based access</h3>
      <p>Add GTFS public-transport travel times so the periphery is judged on realistic commutes,
      not just walking — the metro line reshapes access dramatically.</p></div>
    <div class="rec"><span class="tag">Data</span><h3>Capacity weighting</h3>
      <p>Join school places, hospital beds and pharmacy hours so a single large facility isn't
      counted the same as a small one.</p></div>
    <div class="rec"><span class="tag">Temporal</span><h3>Opening-hours access</h3>
      <p>Recompute coverage for evenings/weekends using OSM <code>opening_hours</code> — 24/7
      pharmacy deserts differ from daytime ones.</p></div>
    <div class="rec"><span class="tag">Validation</span><h3>Ground-truth OSM completeness</h3>
      <p>Cross-check counts against municipal registers; OSM under-maps some public facilities,
      which would understate access in specific districts.</p></div>
  </div>
</section>

<section><div class="measure">
  <h2>Method, briefly</h2>
  <ul>
    <li><strong>Population</strong> — Census-2021 1 km grid area-weighted onto neighbourhoods
    ({stats['population']:,.0f} of the bbox total retained inside the boundaries).</li>
    <li><strong>Services</strong> — {stats['services']:,} OSM POIs (Overpass) across six amenity/shop tags.</li>
    <li><strong>Walking access</strong> — OSM pedestrian graph; nearest-service network distance via
    multi-source Dijkstra; coverage = residents within 800 m (~10 min). Evaluated at 1 km grid
    resolution, so figures rank neighbourhoods well but are coarse at street level.</li>
    <li><strong>Index & clusters</strong> — equal-weight min-max blend of coverage; Local Moran's I
    (queen contiguity) for hotspots.</li>
  </ul>
  <div class="callout">An interactive Mapbox version — switchable metrics and toggleable service
  layers — is generated at <code>outputs/interactive/index.html</code>.</div>
</div></section>

</div>
<footer><div class="wrap"><p>Sofia access-to-services study · data © OpenStreetMap contributors (ODbL),
Eurostat/NSI Census 2021 GEOSTAT grid · analysis in Python (GeoPandas, OSMnx, PySAL).</p></div></footer>
</body></html>"""

(config.OUTPUTS / "report.html").write_text(HTML)
print("wrote report.html", f"({len(HTML)/1024:.0f} KB)")
