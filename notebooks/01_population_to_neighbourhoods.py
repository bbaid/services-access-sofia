# %% [markdown]
# # 01 · Population → Neighbourhoods
#
# Disaggregate the 1 km Census-2021 population grid onto Sofia's 310 neighbourhoods
# using **area-weighted interpolation**, and derive area, density and age shares.

# %%
import sys, pathlib
_ROOT = pathlib.Path.cwd()
_ROOT = _ROOT if (_ROOT / "src").exists() else _ROOT.parent
sys.path.insert(0, str(_ROOT / "src"))

import geopandas as gpd
import shapely.geometry as sg
from sofia_access import config, geo

# %% [markdown]
# ## Load boundaries and clip the population grid to Sofia

# %%
neigh = gpd.read_file(config.BOUNDARIES_GEOJSON)
neigh = neigh[["id", "kvname", "prefname", "type_kv", "geometry"]].copy()
print("neighbourhoods:", len(neigh), "| crs:", neigh.crs)

grid = gpd.read_file(config.POP_GDB, layer=config.POP_LAYER)
bbox = sg.box(*neigh.total_bounds)
grid_sofia = grid.to_crs(config.CRS_WGS84)
grid_sofia = grid_sofia[grid_sofia.intersects(bbox)].copy()
print("grid tiles over Sofia:", len(grid_sofia),
      "| total pop:", int(grid_sofia["T"].sum()))

# %% [markdown]
# ## Area-weighted disaggregation
# Each tile's population is shared among the neighbourhoods it overlaps, in
# proportion to intersected area (see `geo.areal_interpolate_population`).

# %%
neigh_pop = geo.areal_interpolate_population(neigh, grid_sofia)

# derived metrics (metric CRS for area in km^2)
neigh_pop["area_km2"] = neigh_pop.to_crs(config.CRS_METRIC).geometry.area / 1e6
neigh_pop["pop_density"] = neigh_pop["T"] / neigh_pop["area_km2"]
neigh_pop["share_u15"] = (neigh_pop["Y_LT15"] / neigh_pop["T"]).fillna(0)
neigh_pop["share_65plus"] = (neigh_pop["Y_GE65"] / neigh_pop["T"]).fillna(0)

# %% [markdown]
# ## Reconciliation check
# Disaggregated total should match the source grid total (small loss is expected
# where tiles straddle the municipality edge).

# %%
src_total = grid_sofia["T"].sum()
out_total = neigh_pop["T"].sum()
print(f"grid total (Sofia bbox): {src_total:,.0f}")
print(f"assigned to neighbourhoods: {out_total:,.0f}")
print(f"retained: {out_total / src_total:.1%}")
assert neigh_pop["T"].min() >= 0
assert not neigh_pop["T"].isna().any()

# %%
neigh_pop.sort_values("T", ascending=False)[
    ["kvname", "T", "area_km2", "pop_density", "share_65plus"]
].head(10)

# %% [markdown]
# ## Save

# %%
neigh_pop.to_file(config.NEIGH_POP, driver="GPKG")
print("wrote", config.NEIGH_POP)
