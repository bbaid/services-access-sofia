# %% [markdown]
# # 04 · Analytics & composite access index
#
# Combine population, service counts and walking access into the neighbourhood metric
# table: **density**, **per-capita** (incl. age-targeted), a **composite Access Index**,
# an **equity flag**, and **LISA hotspots** of under-/over-service.

# %%
import sys, pathlib
_ROOT = pathlib.Path.cwd()
_ROOT = _ROOT if (_ROOT / "src").exists() else _ROOT.parent
sys.path.insert(0, str(_ROOT / "src"))

import geopandas as gpd
import numpy as np
import pandas as pd
from sofia_access import config, geo

# %%
neigh = gpd.read_file(config.NEIGH_POP)
services = gpd.read_file(config.SERVICES)
access = gpd.read_file(config.PROCESSED / "neighbourhoods_access.gpkg")

# %% [markdown]
# ## Service counts, density and per-capita ratios
# Per-capita uses an age-appropriate denominator per service (schools/kindergartens →
# children <15; hospitals/pharmacies → elderly 65+; police/supermarkets → everyone).

# %%
counts = (services.groupby(["neigh_id", "service_type"]).size()
          .unstack(fill_value=0))
counts.columns = [f"n_{c}" for c in counts.columns]
df = neigh.merge(counts, left_on="id", right_index=True, how="left")
for s in config.SERVICE_TYPES:
    df[f"n_{s}"] = df.get(f"n_{s}", 0).fillna(0).astype(int)

df["n_total"] = df[[f"n_{s}" for s in config.SERVICE_TYPES]].sum(axis=1)

# density (per km^2) and per-capita (per 1,000 of relevant group)
df["dens_total"] = df["n_total"] / df["area_km2"]
for s in config.SERVICE_TYPES:
    df[f"dens_{s}"] = df[f"n_{s}"] / df["area_km2"]
    denom = df[config.SERVICE_DENOMINATOR[s]].replace(0, np.nan)
    df[f"percap_{s}"] = 1000 * df[f"n_{s}"] / denom

# %% [markdown]
# ## Merge walking-access metrics

# %%
acc_cols = ["id"] + [f"cov_{s}" for s in config.SERVICE_TYPES] + \
           [f"dist_{s}" for s in config.SERVICE_TYPES] + ["acc_pop"]
df = df.merge(access[acc_cols], on="id", how="left")

# %% [markdown]
# ## Composite Access Index (0–100)
# For each service, walking coverage is the primary signal (share of residents within a
# 10-min walk). Each service is scaled 0–1 across neighbourhoods and averaged with equal
# weight, then rescaled to 0–100. Neighbourhoods with population are scored; empty ones
# are left NaN.

# %%
pop_mask = df["T"] > 5  # ignore essentially-unpopulated polygons
cov_cols = [f"cov_{s}" for s in config.SERVICE_TYPES]
sub = df.loc[pop_mask, cov_cols].fillna(0)
scaled = sub.apply(geo.minmax, axis=0)
df.loc[pop_mask, "access_index"] = 100 * scaled.mean(axis=1)
df["access_rank"] = df["access_index"].rank(ascending=False, method="min")

# underserved = bottom tercile of populated neighbourhoods
q = df.loc[pop_mask, "access_index"].quantile([1/3, 2/3])
df["access_class"] = pd.cut(df["access_index"], [-1, q.iloc[0], q.iloc[1], 101],
                            labels=["underserved", "moderate", "well-served"])

# %% [markdown]
# ## Equity flag
# Vulnerable **and** underserved: an above-median share of children or elderly *and*
# below-median access — where service gaps hit dependent populations hardest.

# %%
med_access = df.loc[pop_mask, "access_index"].median()
med_old = df.loc[pop_mask, "share_65plus"].median()
med_young = df.loc[pop_mask, "share_u15"].median()
df["vulnerable_underserved"] = (
    pop_mask
    & (df["access_index"] < med_access)
    & ((df["share_65plus"] > med_old) | (df["share_u15"] > med_young))
)
print("vulnerable & underserved neighbourhoods:",
      int(df["vulnerable_underserved"].sum()))

# %% [markdown]
# ## Spatial hotspots (LISA) of the access index
# Local Moran's I on the composite index flags statistically significant clusters —
# `LL` cold spots are contiguous service deserts, `HH` are well-served cores.

# %%
try:
    from libpysal.weights import Queen
    from esda.moran import Moran_Local

    g = df[pop_mask & df["access_index"].notna()].copy().reset_index(drop=True)
    w = Queen.from_dataframe(g, use_index=False)
    w.transform = "r"
    lm = Moran_Local(g["access_index"].values, w, seed=42)
    labels = np.array(["ns", "HH", "LH", "LL", "HL"])
    sig = lm.p_sim < 0.05
    g["lisa"] = np.where(sig, labels[lm.q], "ns")
    df = df.merge(g[["id", "lisa"]], on="id", how="left")
    df["lisa"] = df["lisa"].fillna("ns")
    print(df["lisa"].value_counts())
except Exception as e:
    print("LISA skipped:", e)
    df["lisa"] = "ns"

# %% [markdown]
# ## Save metric table + CSV

# %%
df.to_file(config.NEIGH_METRICS, driver="GPKG")
csv_cols = ["id", "kvname", "T", "area_km2", "pop_density", "share_u15", "share_65plus",
            "n_total", "dens_total", "access_index", "access_rank", "access_class",
            "vulnerable_underserved", "lisa"] + \
           [f"n_{s}" for s in config.SERVICE_TYPES] + \
           [f"cov_{s}" for s in config.SERVICE_TYPES] + \
           [f"percap_{s}" for s in config.SERVICE_TYPES]
df[csv_cols].to_csv(config.TABLES / "neighbourhood_metrics.csv", index=False)
print("wrote", config.NEIGH_METRICS, "and neighbourhood_metrics.csv")

# %% [markdown]
# ## City-wide summary

# %%
summary = {
    "population (assigned)": int(df["T"].sum()),
    "neighbourhoods": int(len(df)),
    "populated neighbourhoods": int(pop_mask.sum()),
}
for s in config.SERVICE_TYPES:
    summary[f"{s} count"] = int(df[f"n_{s}"].sum())
pd.Series(summary).to_frame("value")
