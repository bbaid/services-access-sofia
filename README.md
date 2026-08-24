# Sofia — Access to Basic Services

Neighbourhood-level analysis of how well Sofia's 310 `kvartali` are served by six basic
services (hospitals, schools, kindergartens, police, supermarkets, pharmacies), combining
OpenStreetMap facilities with the Census-2021 1 km population grid.

## Input data (not redistributed)
The **NSI Census-2021 1 km population grid** (`data/input/population_grid_2022.gdb`) is **not
included in this repository** — its licence forbids redistribution. Obtain it from the National
Statistical Institute and place it at `data/input/population_grid_2022.gdb/` before running the
notebooks. The neighbourhood boundaries (`data/input/kvartali_*.geojson`) are tracked.

## Outputs
- **Report** — `outputs/report.html` (self-contained, published as an Artifact) and `outputs/report.md`.
- **Static maps** — `outputs/maps/*.png` (matplotlib choropleths + service overlays).
- **Interactive map** — `outputs/interactive/index.html` (Mapbox GL JS; needs a token, see below).
- **Metric table** — `outputs/tables/neighbourhood_metrics.csv`.
- **Geodata** — `data/processed/*.gpkg`.

## Pipeline (`notebooks/`, run in order)
| # | Notebook | Does |
|---|---|---|
| 01 | `population_to_neighbourhoods` | Area-weighted disaggregation of the 1 km grid onto neighbourhoods; density & age shares |
| 02 | `fetch_osm_services` | Overpass fetch of the six service types → points, assigned to neighbourhoods |
| 03 | `network_accessibility` | OSM pedestrian graph; nearest-service walking distance (multi-source Dijkstra); 10-min coverage |
| 04 | `analytics_indices` | Density, per-capita (age-targeted), composite access index, equity flag, LISA hotspots |
| 05 | `static_maps` | matplotlib choropleths → `outputs/maps/` |
| 06 | `interactive_mapbox` | Builds the standalone Mapbox HTML |
| 07 | `report` | Builds `report.md` + `report.html` |

Shared logic lives in `src/sofia_access/` (config/CRS, Overpass client, disaggregation, viz).

## Environment
Conda env `geo` (Python 3.12). Base has geopandas/shapely/fiona/matplotlib/mapclassify/jupyter;
extras in `requirements-extra.txt` (`osmnx`, `contextily`, `esda`, `libpysal`). Run notebooks
with the `geo` kernel. Overpass responses and the walk graph are cached under `data/cache/`.

## Interactive map — Mapbox token
Put a **public** token in `config.local.json` (git-ignored), then re-run notebook 06:
```json
{ "mapbox_token": "pk.your_token_here" }
```

## Publishing to GitHub Pages
The map is served from `docs/` (Settings → Pages → branch `main`, folder `/docs`) at
<https://bbaid.github.io/services-access-sofia/>. To republish after regenerating it:
```bash
scripts/publish.sh                    # copy map → docs/, commit, push
scripts/publish.sh -m "message"       # custom commit message
scripts/publish.sh --no-push          # commit only
```
The script refuses to publish a placeholder/empty token and skips the commit when the map
is unchanged. **Restrict the public token to `https://bbaid.github.io/*` before it goes live.**

## Methodology notes & caveats
- Walking access is evaluated at **1 km grid resolution** — good for ranking neighbourhoods,
  coarse at street level.
- Service inventory is **OSM-derived** and inherits its completeness; `amenity=hospital` includes
  polyclinics/clinics. Cross-check against municipal registers before operational use.
- Population is areal-interpolated; ~92% of the bbox grid total falls inside the neighbourhood
  boundaries (the rest is in tiles outside the `kvartali`).

Data © OpenStreetMap contributors (ODbL) · Eurostat/NSI Census 2021 GEOSTAT grid.
