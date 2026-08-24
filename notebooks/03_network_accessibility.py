# %% [markdown]
# # 03 · Street-network walking accessibility
#
# Build Sofia's pedestrian network (OSM, via osmnx), then for each service type compute
# the **network walking distance from every node to its nearest service** in a single
# multi-source Dijkstra pass. Populated 1 km tiles are snapped to the network; results
# are aggregated (population-weighted) to neighbourhoods.
#
# *Resolution note:* population is only available on a 1 km census grid, so walking
# distances are evaluated at tile centroids — fine for ranking neighbourhoods, coarse
# for individual street-level access.

# %%
import sys, pathlib
_ROOT = pathlib.Path.cwd()
_ROOT = _ROOT if (_ROOT / "src").exists() else _ROOT.parent
sys.path.insert(0, str(_ROOT / "src"))

import warnings
import geopandas as gpd
import numpy as np
import osmnx as ox
import shapely.geometry as sg
from sofia_access import config, geo

warnings.filterwarnings("ignore")
CUTOFF_M = 4000.0

# %% [markdown]
# ## Build (or load) the pedestrian network for Sofia

# %%
neigh = gpd.read_file(config.NEIGH_POP)
services = gpd.read_file(config.SERVICES)

graph_path = config.CACHE / "sofia_walk.graphml"
if graph_path.exists():
    G = ox.load_graphml(graph_path)
    print("loaded cached graph")
else:
    area = neigh.to_crs(config.CRS_WGS84).union_all()
    G = ox.graph_from_polygon(area, network_type="walk", simplify=True)
    ox.save_graphml(G, graph_path)
    print("downloaded + cached graph")
G_und = G.to_undirected()
print("nodes:", G.number_of_nodes(), "| edges:", G.number_of_edges())

# %% [markdown]
# ## Snap populated tiles and services to the nearest network nodes

# %%
grid = gpd.read_file(config.POP_GDB, layer=config.POP_LAYER).to_crs(config.CRS_WGS84)
bbox = sg.box(*neigh.total_bounds)
tiles = grid[grid.intersects(bbox) & (grid["T"] > 0)].copy()
tiles["cx"] = tiles.geometry.centroid.x
tiles["cy"] = tiles.geometry.centroid.y
tiles["node"] = ox.distance.nearest_nodes(G, tiles["cx"].values, tiles["cy"].values)
print("populated tiles:", len(tiles))

svc_nodes = {}
for stype, grp in services.groupby("service_type"):
    nodes = ox.distance.nearest_nodes(G, grp.geometry.x.values, grp.geometry.y.values)
    svc_nodes[stype] = list(nodes)

# %% [markdown]
# ## Distance to nearest service per type (multi-source Dijkstra)

# %%
for stype in config.SERVICE_TYPES:
    dist_map = geo.nearest_service_distance(G_und, svc_nodes.get(stype, []),
                                            tiles["node"].values, cutoff=CUTOFF_M)
    d = tiles["node"].map(dist_map)
    tiles[f"dist_{stype}"] = d  # NaN => farther than cutoff
    tiles[f"cov_{stype}"] = (d <= config.WALK_THRESHOLD_M).astype(float)
    covered = np.average(tiles[f"cov_{stype}"], weights=tiles["T"])
    print(f"{stype:12s} pop within {config.WALK_THRESHOLD_M} m walk: {covered:6.1%}")

# %% [markdown]
# ## Aggregate to neighbourhoods (population-weighted, area-interpolated)
# Re-use the area-weighted split of tile population across neighbourhoods so that
# coverage of a tile is shared to the neighbourhoods it overlaps.

# %%
n_metric = neigh.to_crs(config.CRS_METRIC)[["id", "geometry"]].copy()
t_metric = tiles.to_crs(config.CRS_METRIC).copy()
t_metric["_tile_area"] = t_metric.geometry.area

cov_cols = [f"cov_{s}" for s in config.SERVICE_TYPES]
dist_cols = [f"dist_{s}" for s in config.SERVICE_TYPES]
inter = gpd.overlay(n_metric, t_metric[["T", "_tile_area", *cov_cols, *dist_cols,
                                        "geometry"]], how="intersection")
inter["_w"] = inter.geometry.area / inter["_tile_area"]
inter["_popw"] = inter["T"] * inter["_w"]     # population of this tile-piece

rows = {}
for nid, grp in inter.groupby("id"):
    w = grp["_popw"]
    wsum = w.sum()
    rec = {"acc_pop": wsum}
    for s in config.SERVICE_TYPES:
        rec[f"cov_{s}"] = np.average(grp[f"cov_{s}"], weights=w) if wsum > 0 else np.nan
        dd = grp[f"dist_{s}"]
        m = dd.notna() & (w > 0)
        rec[f"dist_{s}"] = np.average(dd[m], weights=w[m]) if m.any() else np.nan
    rows[nid] = rec

acc = gpd.GeoDataFrame.from_dict(rows, orient="index")
acc.index.name = "id"
acc = acc.reset_index()
print(acc[["id", "acc_pop"] + cov_cols].head())

# %% [markdown]
# ## Save

# %%
out = neigh.merge(acc, on="id", how="left")
out.to_file(config.PROCESSED / "neighbourhoods_access.gpkg", driver="GPKG")
tiles.to_crs(config.CRS_WGS84).to_file(config.PROCESSED / "tiles_access.gpkg", driver="GPKG")
print("wrote neighbourhoods_access.gpkg and tiles_access.gpkg")
