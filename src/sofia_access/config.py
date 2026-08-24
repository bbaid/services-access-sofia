"""Project paths, CRS constants, and service-type definitions."""
from __future__ import annotations

import json
from pathlib import Path

# --- paths -------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
INPUT = DATA / "input"
PROCESSED = DATA / "processed"
CACHE = DATA / "cache"
OUTPUTS = ROOT / "outputs"
TABLES = OUTPUTS / "tables"
MAPS = OUTPUTS / "maps"
INTERACTIVE = OUTPUTS / "interactive"

for _p in (PROCESSED, CACHE, TABLES, MAPS, INTERACTIVE):
    _p.mkdir(parents=True, exist_ok=True)

# input files
BOUNDARIES_GEOJSON = INPUT / "kvartali_26_sofpr_20190101.geojson"
POP_GDB = INPUT / "population_grid_2022.gdb"
POP_LAYER = "grid_1km_poly_BG_POP_Census2021"

# processed artifacts
NEIGH_POP = PROCESSED / "neighbourhoods_pop.gpkg"
SERVICES = PROCESSED / "services.gpkg"
NEIGH_METRICS = PROCESSED / "neighbourhoods_metrics.gpkg"

# --- CRS ---------------------------------------------------------------------
CRS_WGS84 = 4326          # web / lon-lat
CRS_METRIC = 32634        # UTM zone 34N — Sofia, metres (areas & distances)
CRS_GRID = 3035           # LAEA Europe — population grid native

# --- service types -----------------------------------------------------------
# key -> (label, OSM tag filters). Each filter is (osm_key, value).
SERVICE_TYPES = {
    "hospital":     {"label": "Hospitals",      "tags": [("amenity", "hospital")]},
    "school":       {"label": "Schools",        "tags": [("amenity", "school")]},
    "kindergarten": {"label": "Kindergartens",  "tags": [("amenity", "kindergarten")]},
    "police":       {"label": "Police",         "tags": [("amenity", "police")]},
    "supermarket":  {"label": "Supermarkets",   "tags": [("shop", "supermarket")]},
    "pharmacy":     {"label": "Pharmacies",     "tags": [("amenity", "pharmacy")]},
}

# Which population denominator each service is most relevant to (for per-capita).
#   "T" total, "Y_LT15" children, "Y_GE65" elderly
SERVICE_DENOMINATOR = {
    "hospital": "Y_GE65",
    "school": "Y_LT15",
    "kindergarten": "Y_LT15",
    "police": "T",
    "supermarket": "T",
    "pharmacy": "Y_GE65",
}

# walking coverage threshold (metres, ~10 min at 4.8 km/h)
WALK_THRESHOLD_M = 800

# population fields carried through the pipeline
POP_FIELDS = ["T", "M", "F", "Y_LT15", "Y15_64", "Y_GE65"]


def load_config() -> dict:
    """Read config.local.json (untracked) if present, else {}."""
    p = ROOT / "config.local.json"
    if p.exists():
        return json.loads(p.read_text())
    return {}


def mapbox_token() -> str:
    return load_config().get("mapbox_token", "")
