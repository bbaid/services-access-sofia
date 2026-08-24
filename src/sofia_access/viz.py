"""Shared matplotlib styling helpers for static choropleth maps."""
from __future__ import annotations

import matplotlib.pyplot as plt

from . import config


def choropleth(gdf, column, title, cmap="viridis", scheme="quantiles", k=6,
               legend_label=None, basemap=True, missing_label="no data",
               figsize=(10, 10), ax=None):
    """Plot a classified choropleth in Web Mercator with an optional basemap."""
    g = gdf.to_crs(3857)
    if ax is None:
        _, ax = plt.subplots(figsize=figsize)

    plot_kwargs = dict(
        column=column, cmap=cmap, linewidth=0.2, edgecolor="white",
        legend=True, ax=ax,
        legend_kwds={"title": legend_label or column, "loc": "lower left",
                     "fontsize": 8, "title_fontsize": 9},
        missing_kwds={"color": "#dddddd", "label": missing_label},
    )
    if scheme:
        plot_kwargs.update(scheme=scheme, k=k)
    g.plot(**plot_kwargs)

    if basemap:
        try:
            import contextily as cx
            cx.add_basemap(ax, source=cx.providers.CartoDB.PositronNoLabels,
                           attribution_size=5)
        except Exception:
            pass

    ax.set_title(title, fontsize=14, fontweight="bold")
    ax.set_axis_off()
    return ax


def save(fig_or_ax, name):
    """Save a figure to outputs/maps/<name>.png (tight)."""
    ax = fig_or_ax.axes[0] if hasattr(fig_or_ax, "axes") and not hasattr(fig_or_ax, "figure") else fig_or_ax
    fig = ax.get_figure() if hasattr(ax, "get_figure") else fig_or_ax
    path = config.MAPS / f"{name}.png"
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    return path
