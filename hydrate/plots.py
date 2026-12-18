"""Plotting helpers. They take data in and return a matplotlib Figure; no data ships with them."""

from __future__ import annotations

from collections.abc import Sequence

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure


def _spans(values: pd.Series):
    """(start, end, value) for each run of equal, non-missing values in a series.

    A span ends where the next one starts, so a run of one sample still has a width. The last
    span ends one sample step after its last sample.
    """
    v = values.to_numpy(dtype=object)
    idx = values.index
    step = idx[-1] - idx[-2] if len(idx) > 1 else 0

    def same(a, b):
        if pd.isna(a) or pd.isna(b):
            return pd.isna(a) and pd.isna(b)
        return a == b

    start = 0
    for i in range(1, len(v) + 1):
        if i == len(v) or not same(v[i], v[start]):
            if not pd.isna(v[start]):
                end = idx[i] if i < len(v) else idx[-1] + step
                yield idx[start], end, v[start]
            start = i


def instance(
    df: pd.DataFrame,
    columns: Sequence[str],
    label_col: str = "class",
    shade_except: Sequence = (0,),
    title: str = "",
) -> Figure:
    """One panel per variable, sharing the time axis. Spans where `label_col` is anything
    other than the values in `shade_except` are shaded, one colour per label value."""
    fig, axes = plt.subplots(
        len(columns), 1, figsize=(10, 1.8 * len(columns)), sharex=True, squeeze=False
    )
    axes = axes[:, 0]
    colours: dict = {}
    if label_col in df:
        spans = [s for s in _spans(df[label_col]) if s[2] not in shade_except]
        palette = plt.rcParams["axes.prop_cycle"].by_key()["color"]
        for _, _, value in spans:
            colours.setdefault(value, palette[(len(colours) + 1) % len(palette)])
    else:
        spans = []
    for ax, col in zip(axes, columns, strict=True):
        ax.plot(df.index, df[col], linewidth=0.8)
        ax.set_ylabel(col)
        for a, b, value in spans:
            ax.axvspan(a, b, color=colours[value], alpha=0.2, linewidth=0)
    if colours:
        handles = [plt.Rectangle((0, 0), 1, 1, color=c, alpha=0.2) for c in colours.values()]
        axes[0].legend(handles, [f"{label_col} = {v:g}" for v in colours], loc="upper right")
    if title:
        axes[0].set_title(title)
    fig.tight_layout()
    return fig


def counts(table: pd.DataFrame, title: str = "") -> Figure:
    """Grouped bars from a count table (rows = groups, columns = series), e.g. inventory output."""
    table = table.drop(index="all", columns="all", errors="ignore")
    fig, ax = plt.subplots(figsize=(max(4, 0.5 * len(table) + 2), 3.5))
    width = 0.8 / max(1, table.shape[1])
    x = np.arange(len(table))
    for i, col in enumerate(table.columns):
        ax.bar(x + i * width, table[col].to_numpy(), width, label=str(col))
    ax.set_xticks(
        x + width * (table.shape[1] - 1) / 2, [str(i) for i in table.index], rotation=45, ha="right"
    )
    ax.legend()
    if title:
        ax.set_title(title)
    fig.tight_layout()
    return fig


def lead_time_vs_false_alarms(
    lead_minutes, false_alarms_per_day, labels: Sequence[str] | None = None
) -> Figure:
    """Scatter of warning lead time against false alarms per day, one point per setting."""
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.scatter(false_alarms_per_day, lead_minutes, s=14)
    if labels is not None:
        for x, y, t in zip(false_alarms_per_day, lead_minutes, labels, strict=True):
            ax.annotate(str(t), (x, y), fontsize=7, xytext=(3, 3), textcoords="offset points")
    ax.set_xlabel("false alarms per day")
    ax.set_ylabel("lead time (minutes)")
    fig.tight_layout()
    return fig
