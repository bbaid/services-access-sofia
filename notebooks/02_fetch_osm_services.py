# %% [markdown]
# # 02 · Fetch OSM services
#
# Pull the six basic-service types from OpenStreetMap (Overpass API) over the Sofia
# bounding box, convert to points, and assign each to a neighbourhood.

# %%
import sys, pathlib
_ROOT = pathlib.Path.cwd()
_ROOT = _ROOT if (_ROOT / "src").exists() else _ROOT.parent
sys.path.insert(0, str(_ROOT / "src"))

import geopandas as gpd
from sofia_access import config, overpass

# %% [markdown]
# ## Query Overpass over the Sofia bbox
# `nwr` catches nodes, ways and relations (buildings), returned with a `center`.
# Raw JSON is cached to `data/cache/` so re-runs are offline.

# %%
neigh = gpd.read_file(config.NEIGH_POP)
bounds = tuple(neigh.total_bounds)  # (west, south, east, north)
raw = overpass.fetch_services_raw(bounds)
print("raw elements:", len(raw.get("elements", [])))

services = overpass.elements_to_gdf(raw)
print("service points:", len(services))
print(services["service_type"].value_counts())

# %% [markdown]
# ## Keep only points inside Sofia + assign neighbourhood
# The bbox is rectangular, so clip to the actual neighbourhood polygons and tag each
# POI with the neighbourhood it falls in.

# %%
services = services.to_crs(config.CRS_WGS84)
joined = gpd.sjoin(
    services, neigh[["id", "kvname", "geometry"]],
    how="inner", predicate="within",
).drop(columns="index_right")
joined = joined.rename(columns={"id": "neigh_id"})
print("points inside Sofia neighbourhoods:", len(joined))
print(joined["service_type"].value_counts())

# %% [markdown]
# ## Save

# %%
joined.to_file(config.SERVICES, driver="GPKG")
print("wrote", config.SERVICES)
