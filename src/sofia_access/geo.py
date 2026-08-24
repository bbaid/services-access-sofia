"""Geoprocessing helpers: population disaggregation, normalization, network access."""
from __future__ import annotations

import geopandas as gpd
import numpy as np
import pandas as pd

from . import config


def areal_interpolate_population(neigh: gpd.GeoDataFrame,
                                 grid: gpd.GeoDataFrame,
                                 fields=None) -> gpd.GeoDataFrame:
    """Area-weighted disaggregation of 1 km grid population to neighbourhoods.

    Each grid tile's population is split among the neighbourhoods it overlaps in
    proportion to the intersected area. Both inputs are reprojected to the metric
    CRS so areas are in m^2. Returns `neigh` with population fields added.
    """
    fields = fields or config.POP_FIELDS
    n = neigh.to_crs(config.CRS_METRIC).copy()
    g = grid.to_crs(config.CRS_METRIC).copy()
    g["_tile_area"] = g.geometry.area

    n["_nid"] = np.arange(len(n))
    inter = gpd.overlay(
        n[["_nid", "geometry"]],
        g[["_tile_area", *fields, "geometry"]],
        how="intersection",
        keep_geom_type=True,
    )
    inter["_w"] = inter.geometry.area / inter["_tile_area"]
    for f in fields:
        inter[f] = inter[f] * inter["_w"]
    agg = inter.groupby("_nid")[list(fields)].sum()

    out = n.merge(agg, left_on="_nid", how="left", right_index=True,
                  suffixes=("", "_pop"))
    for f in fields:
        out[f] = out[f].fillna(0.0)
    out = out.drop(columns=["_nid"])
    return out.to_crs(neigh.crs)


def minmax(series: pd.Series) -> pd.Series:
    """Scale a series to 0..1 (constant series -> 0)."""
    s = series.astype(float)
    lo, hi = s.min(), s.max()
    if hi == lo:
        return pd.Series(0.0, index=s.index)
    return (s - lo) / (hi - lo)


def nearest_service_distance(graph, source_nodes, target_nodes, cutoff=4000.0):
    """Network distance from every graph node to its nearest source node.

    One multi-source Dijkstra pass over `graph` (weight='length'), seeded from all
    `source_nodes` (the service locations). Returns {node_id: distance_m} for nodes
    reachable within `cutoff`; `target_nodes` need only be looked up in that dict.
    """
    import networkx as nx

    valid_sources = [n for n in set(source_nodes) if n in graph]
    if not valid_sources:
        return {}
    dist, _ = nx.multi_source_dijkstra(graph, valid_sources, cutoff=cutoff, weight="length")
    return dist
