# %% [markdown]
# # 06 · Interactive Mapbox map
#
# Build a standalone `outputs/interactive/index.html` (Mapbox GL JS): a neighbourhood
# choropleth with a switchable metric, toggleable service-point layers and hover popups.
# The public Mapbox token is read from `config.local.json`.

# %%
import sys, pathlib, json
_ROOT = pathlib.Path.cwd()
_ROOT = _ROOT if (_ROOT / "src").exists() else _ROOT.parent
sys.path.insert(0, str(_ROOT / "src"))

import geopandas as gpd
import numpy as np
from sofia_access import config

TOKEN = config.mapbox_token()
if not TOKEN or TOKEN.startswith("PASTE_"):
    print("WARNING: no Mapbox token in config.local.json — the map will load blank "
          "until you add a public pk.* token.")

# %% [markdown]
# ## Prepare GeoJSON (neighbourhoods + services)

# %%
df = gpd.read_file(config.NEIGH_METRICS).to_crs(4326)
services = gpd.read_file(config.SERVICES).to_crs(4326)

metrics = {
    "access_index": "Composite access index (0–100)",
    "pop_density": "Population density (/km²)",
    "dens_total": "Service density (/km²)",
    "cov_pharmacy": "Pharmacy walk coverage",
    "cov_supermarket": "Supermarket walk coverage",
    "cov_school": "School walk coverage",
    "cov_kindergarten": "Kindergarten walk coverage",
    "cov_hospital": "Hospital walk coverage",
    "cov_police": "Police walk coverage",
}
keep = ["id", "kvname", "T", "area_km2"] + list(metrics) + \
       [f"n_{s}" for s in config.SERVICE_TYPES]
gj = df[keep + ["geometry"]].copy()
for c in keep:
    if gj[c].dtype.kind == "f":
        gj[c] = gj[c].round(3)
neigh_geojson = json.loads(gj.to_json())

svc = services[["service_type", "name", "geometry"]].copy()
svc_geojson = json.loads(svc.to_json())

# domain (2–98 pct) per metric for the color ramp, injected into JS
domains = {}
for m in metrics:
    v = df[m].replace([np.inf, -np.inf], np.nan).dropna()
    lo, hi = (float(np.percentile(v, 2)), float(np.percentile(v, 98))) if len(v) else (0, 1)
    domains[m] = [lo, hi if hi > lo else lo + 1]

# %% [markdown]
# ## Write the HTML

# %%
palette = {"hospital": "#e41a1c", "school": "#377eb8", "kindergarten": "#4daf4a",
           "police": "#984ea3", "supermarket": "#ff7f00", "pharmacy": "#a65628"}
labels = {s: config.SERVICE_TYPES[s]["label"] for s in config.SERVICE_TYPES}
center = [float(df.geometry.union_all().centroid.x),
          float(df.geometry.union_all().centroid.y)]

html = _TEMPLATE = f"""<!doctype html>
<html><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sofia — Access to Basic Services</title>
<link href="https://api.mapbox.com/mapbox-gl-js/v3.9.0/mapbox-gl.css" rel="stylesheet">
<script src="https://api.mapbox.com/mapbox-gl-js/v3.9.0/mapbox-gl.js"></script>
<style>
  body {{ margin:0; font-family:-apple-system,Segoe UI,Roboto,sans-serif; }}
  #map {{ position:absolute; inset:0; }}
  .panel {{ position:absolute; top:12px; left:12px; z-index:2; background:#fff;
    padding:12px 14px; border-radius:10px; box-shadow:0 1px 6px rgba(0,0,0,.25);
    max-width:260px; font-size:13px; }}
  .panel h1 {{ font-size:15px; margin:0 0 8px; }}
  select {{ width:100%; padding:5px; margin-bottom:8px; }}
  .svc label {{ display:flex; align-items:center; gap:6px; margin:2px 0; cursor:pointer; }}
  .dot {{ width:11px; height:11px; border-radius:50%; display:inline-block; }}
  .legend {{ margin-top:8px; }}
  .bar {{ height:10px; border-radius:3px; background:linear-gradient(90deg,#2c7bb6,#ffffbf,#d7191c); }}
  .mapboxgl-popup-content {{ font-size:12px; }}
  .muted {{ color:#666; font-size:11px; }}
</style></head><body>
<div id="map"></div>
<div class="panel">
  <h1>Sofia · access to basic services</h1>
  <label class="muted">Neighbourhood metric</label>
  <select id="metric"></select>
  <div class="legend"><div class="bar"></div>
    <div style="display:flex;justify-content:space-between"><span id="lmin"></span><span id="lmax"></span></div>
  </div>
  <div class="svc" style="margin-top:10px">
    <div class="muted">Service points</div>
    <div id="svcToggles"></div>
  </div>
  <div class="muted" style="margin-top:8px">Data: OSM · Census 2021 grid. Hover a neighbourhood.</div>
</div>
<script>
const TOKEN = {json.dumps(TOKEN)};
const NEIGH = {json.dumps(neigh_geojson)};
const SVC = {json.dumps(svc_geojson)};
const METRICS = {json.dumps(metrics)};
const DOMAINS = {json.dumps(domains)};
const PALETTE = {json.dumps(palette)};
const LABELS = {json.dumps(labels)};
mapboxgl.accessToken = TOKEN;
const map = new mapboxgl.Map({{
  container:'map', style:'mapbox://styles/mapbox/light-v11',
  center:{json.dumps(center)}, zoom:10.2
}});
function ramp(m) {{
  const [lo,hi] = DOMAINS[m]; const mid=(lo+hi)/2;
  return ['interpolate',['linear'],['coalesce',['get',m],lo],
    lo,'#2c7bb6', mid,'#ffffbf', hi,'#d7191c'];
}}
map.on('load', () => {{
  map.addSource('neigh',{{type:'geojson',data:NEIGH}});
  map.addLayer({{id:'fill',type:'fill',source:'neigh',
    paint:{{'fill-color':ramp('access_index'),'fill-opacity':0.75}}}});
  map.addLayer({{id:'line',type:'line',source:'neigh',
    paint:{{'line-color':'#ffffff','line-width':0.4}}}});
  map.addSource('svc',{{type:'geojson',data:SVC}});
  for (const [s,c] of Object.entries(PALETTE)) {{
    map.addLayer({{id:'svc-'+s,type:'circle',source:'svc',
      filter:['==',['get','service_type'],s],
      paint:{{'circle-radius':4,'circle-color':c,'circle-stroke-width':0.6,
        'circle-stroke-color':'#fff'}}, layout:{{visibility:'none'}}}});
  }}
  // metric dropdown
  const sel=document.getElementById('metric');
  for (const [k,v] of Object.entries(METRICS)) {{
    const o=document.createElement('option'); o.value=k; o.textContent=v; sel.appendChild(o);
  }}
  function setMetric(m) {{
    map.setPaintProperty('fill','fill-color',ramp(m));
    document.getElementById('lmin').textContent=DOMAINS[m][0].toFixed(1);
    document.getElementById('lmax').textContent=DOMAINS[m][1].toFixed(1);
  }}
  sel.onchange=()=>setMetric(sel.value); setMetric('access_index');
  // service toggles
  const tg=document.getElementById('svcToggles');
  for (const [s,c] of Object.entries(PALETTE)) {{
    const id='cb-'+s;
    const row=document.createElement('label');
    row.innerHTML=`<input type="checkbox" id="${{id}}"><span class="dot" style="background:${{c}}"></span>${{LABELS[s]}}`;
    tg.appendChild(row);
    row.querySelector('input').onchange=e=>
      map.setLayoutProperty('svc-'+s,'visibility',e.target.checked?'visible':'none');
  }}
  // popup
  const pop=new mapboxgl.Popup({{closeButton:false,closeOnClick:false}});
  map.on('mousemove','fill',e=>{{
    const p=e.features[0].properties; map.getCanvas().style.cursor='pointer';
    pop.setLngLat(e.lngLat).setHTML(
      `<b>${{p.kvname||'—'}}</b><br>Population: ${{Math.round(p.T).toLocaleString()}}`+
      `<br>Access index: ${{p.access_index??'n/a'}}`+
      `<br>Services: ${{['hospital','school','kindergarten','police','supermarket','pharmacy']
        .map(s=>p['n_'+s]).reduce((a,b)=>a+ (+b||0),0)}}`
    ).addTo(map);
  }});
  map.on('mouseleave','fill',()=>{{pop.remove();map.getCanvas().style.cursor='';}});
}});
</script></body></html>"""

out = config.INTERACTIVE / "index.html"
out.write_text(html)
print("wrote", out, f"({out.stat().st_size/1024:.0f} KB)")
