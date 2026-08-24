"""Fetch OSM service POIs via the Overpass API (cached, with mirror fallback)."""
from __future__ import annotations

import json
import time
from pathlib import Path

import geopandas as gpd
import requests
from shapely.geometry import Point

from . import config

OVERPASS_MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]
HEADERS = {"User-Agent": "sofia-services-access/1.0 (neighbourhood accessibility study)"}


def _query_for_bbox(south, west, north, east) -> str:
    """Build one Overpass QL query pulling every service type within a bbox."""
    bbox = f"{south},{west},{north},{east}"
    parts = []
    for skey, spec in config.SERVICE_TYPES.items():
        for k, v in spec["tags"]:
            # nodes, ways and relations, so we catch building-mapped facilities too
            parts.append(f'nwr["{k}"="{v}"]({bbox});')
    body = "\n  ".join(parts)
    return f"[out:json][timeout:180];\n(\n  {body}\n);\nout center tags;"


def fetch_services_raw(bounds, cache_path: Path | None = None, force=False) -> dict:
    """POST the Overpass query (bounds = west,south,east,north in lon/lat). Cache JSON."""
    west, south, east, north = bounds
    if cache_path is None:
        cache_path = config.CACHE / "overpass_services.json"
    if cache_path.exists() and not force:
        return json.loads(cache_path.read_text())

    q = _query_for_bbox(south, west, north, east)
    last_err = None
    for url in OVERPASS_MIRRORS:
        for attempt in range(3):
            try:
                r = requests.post(url, data={"data": q}, headers=HEADERS, timeout=300)
                if r.status_code == 200:
                    data = r.json()
                    cache_path.write_text(json.dumps(data))
                    return data
                last_err = f"{url} -> HTTP {r.status_code}"
            except requests.RequestException as e:
                last_err = f"{url} -> {e!r}"
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"Overpass fetch failed. Last error: {last_err}")


def _classify(tags: dict) -> str | None:
    """Map an element's tags back to one of our service keys (first match wins)."""
    for skey, spec in config.SERVICE_TYPES.items():
        for k, v in spec["tags"]:
            if tags.get(k) == v:
                return skey
    return None


def elements_to_gdf(raw: dict) -> gpd.GeoDataFrame:
    """Convert raw Overpass JSON into a point GeoDataFrame (EPSG:4326)."""
    rows = []
    for el in raw.get("elements", []):
        tags = el.get("tags", {})
        skey = _classify(tags)
        if skey is None:
            continue
        if el["type"] == "node":
            lon, lat = el.get("lon"), el.get("lat")
        else:  # way / relation -> use the 'center' Overpass returns with `out center`
            c = el.get("center", {})
            lon, lat = c.get("lon"), c.get("lat")
        if lon is None or lat is None:
            continue
        rows.append({
            "osm_type": el["type"],
            "osm_id": el["id"],
            "service_type": skey,
            "name": tags.get("name"),
            "geometry": Point(lon, lat),
        })
    gdf = gpd.GeoDataFrame(rows, geometry="geometry", crs=config.CRS_WGS84)
    # dedupe: same osm element can only appear once; also drop exact-coincident dupes
    gdf = gdf.drop_duplicates(subset=["osm_type", "osm_id"]).reset_index(drop=True)
    return gdf
