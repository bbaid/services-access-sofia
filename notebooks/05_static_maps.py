# %% [markdown]
# # 05 · Static maps (matplotlib)
#
# Publication-style choropleths and service-point overlays saved to `outputs/maps/`.

# %%
import sys, pathlib
_ROOT = pathlib.Path.cwd()
_ROOT = _ROOT if (_ROOT / "src").exists() else _ROOT.parent
sys.path.insert(0, str(_ROOT / "src"))

import warnings
import geopandas as gpd
import matplotlib.pyplot as plt
from sofia_access import config, viz

warnings.filterwarnings("ignore")
plt.rcParams["figure.dpi"] = 110

df = gpd.read_file(config.NEIGH_METRICS)
services = gpd.read_file(config.SERVICES)

# %% [markdown]
# ## Population density

# %%
ax = viz.choropleth(df, "pop_density", "Sofia — population density (people / km²)",
                    cmap="magma", scheme="quantiles", k=6, legend_label="people / km²")
viz.save(ax, "01_population_density"); plt.show()

# %% [markdown]
# ## Composite Access Index

# %%
ax = viz.choropleth(df[df["access_index"].notna()], "access_index",
                    "Composite access to basic services (0–100)",
                    cmap="RdYlGn", scheme="quantiles", k=6, legend_label="index")
viz.save(ax, "02_access_index"); plt.show()

# %% [markdown]
# ## Walking coverage per service (small multiples)
# Share of residents within an ~800 m (10-min) walk of each service type.

# %%
fig, axes = plt.subplots(2, 3, figsize=(20, 13))
for ax, s in zip(axes.ravel(), config.SERVICE_TYPES):
    d = df.copy()
    d["pct"] = d[f"cov_{s}"] * 100
    viz.choropleth(d[d["pct"].notna()], "pct", config.SERVICE_TYPES[s]["label"],
                   cmap="YlGnBu", scheme="quantiles", k=5,
                   legend_label="% pop ≤10-min walk", basemap=True, ax=ax)
fig.suptitle("Walking coverage by service type", fontsize=18, fontweight="bold")
fig.savefig(config.MAPS / "03_walking_coverage.png", dpi=150, bbox_inches="tight",
            facecolor="white")
plt.show()

# %% [markdown]
# ## Service density per km² (small multiples)

# %%
fig, axes = plt.subplots(2, 3, figsize=(20, 13))
for ax, s in zip(axes.ravel(), config.SERVICE_TYPES):
    viz.choropleth(df, f"dens_{s}", config.SERVICE_TYPES[s]["label"],
                   cmap="plasma", scheme="quantiles", k=5,
                   legend_label="per km²", basemap=True, ax=ax)
fig.suptitle("Service density by type (per km²)", fontsize=18, fontweight="bold")
fig.savefig(config.MAPS / "04_service_density.png", dpi=150, bbox_inches="tight",
            facecolor="white")
plt.show()

# %% [markdown]
# ## Equity — vulnerable & underserved neighbourhoods

# %%
fig, ax = plt.subplots(figsize=(10, 10))
base = df.to_crs(3857)
base.plot(ax=ax, color="#eeeeee", edgecolor="white", linewidth=0.2)
vu = base[base["vulnerable_underserved"] == 1]
vu.plot(ax=ax, color="#d7191c", edgecolor="white", linewidth=0.3,
        label="vulnerable & underserved")
try:
    import contextily as cx
    cx.add_basemap(ax, source=cx.providers.CartoDB.PositronNoLabels)
except Exception:
    pass
ax.set_title("High child/elderly share + below-median access", fontsize=14,
             fontweight="bold")
ax.legend(loc="lower left"); ax.set_axis_off()
viz.save(ax, "05_vulnerable_underserved"); plt.show()

# %% [markdown]
# ## LISA clusters of the access index

# %%
lisa_colors = {"HH": "#d7191c", "LL": "#2c7bb6", "LH": "#abd9e9",
               "HL": "#fdae61", "ns": "#eeeeee"}
fig, ax = plt.subplots(figsize=(10, 10))
b = df.to_crs(3857)
for cls, col in lisa_colors.items():
    part = b[b["lisa"] == cls]
    if len(part):
        lbl = {"HH": "well-served core", "LL": "service desert",
               "LH": "low (near high)", "HL": "high (near low)", "ns": "not sig."}[cls]
        part.plot(ax=ax, color=col, edgecolor="white", linewidth=0.2, label=lbl)
try:
    import contextily as cx
    cx.add_basemap(ax, source=cx.providers.CartoDB.PositronNoLabels)
except Exception:
    pass
ax.set_title("Access-index hotspots (Local Moran's I)", fontsize=14, fontweight="bold")
ax.legend(loc="lower left", fontsize=8); ax.set_axis_off()
viz.save(ax, "06_lisa_clusters"); plt.show()

# %% [markdown]
# ## All service locations

# %%
fig, ax = plt.subplots(figsize=(11, 11))
df.to_crs(3857).plot(ax=ax, color="white", edgecolor="#cccccc", linewidth=0.2)
palette = {"hospital": "#e41a1c", "school": "#377eb8", "kindergarten": "#4daf4a",
           "police": "#984ea3", "supermarket": "#ff7f00", "pharmacy": "#a65628"}
s3857 = services.to_crs(3857)
for s, col in palette.items():
    part = s3857[s3857["service_type"] == s]
    part.plot(ax=ax, color=col, markersize=6, label=config.SERVICE_TYPES[s]["label"])
try:
    import contextily as cx
    cx.add_basemap(ax, source=cx.providers.CartoDB.PositronNoLabels)
except Exception:
    pass
ax.set_title("OSM service locations in Sofia", fontsize=14, fontweight="bold")
ax.legend(loc="lower left", fontsize=8); ax.set_axis_off()
viz.save(ax, "07_service_locations"); plt.show()
print("saved static maps to", config.MAPS)
