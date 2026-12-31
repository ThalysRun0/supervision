from __future__ import annotations

import re

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def events_histogram(events: pd.DataFrame) -> go.Figure | None:
    if events is None or events.empty:
        return None
    return px.histogram(
        events,
        x="timestamp",
        color="source",
        nbins=50,
        title="Weak signals detected in logs",
        labels={"timestamp": "Hour", "count": "Events"},
    )


def process_categories_figure(processes: pd.DataFrame) -> go.Figure | None:
    if processes is None or processes.empty or "category" not in processes.columns:
        return None
    exploded = processes.explode("category").dropna(subset=["category"])
    if exploded.empty:
        return None
    fig = px.histogram(
        exploded,
        x="category",
        color="category",
        labels={"category": "Categories"},
    )
    fig.update_layout(
        bargap=0.2,
        xaxis_title="Categories",
        yaxis_title="Process count",
        showlegend=False,
    )
    return fig


def irq_heatmap_figure(irqs: pd.DataFrame, top_n: int = 10) -> go.Figure | None:
    if irqs is None or irqs.empty:
        return None

    cpu_cols = [c for c in irqs.columns if re.fullmatch(r"CPU\d+", str(c))]
    if not cpu_cols:
        return None

    # Rank by total IRQ count across all CPUs (the old code sorted by the
    # constant `num_cpu`, so "top 10" was just the first 10 lines in file order).
    ranked = (
        irqs.assign(_total=irqs[cpu_cols].sum(axis=1))
        .sort_values("_total", ascending=False)
        .head(top_n)
    )

    melted = ranked.melt(
        id_vars=["device"],
        value_vars=cpu_cols,
        var_name="CPU",
        value_name="Irq",
    )
    pivot = melted.pivot_table(
        index="device", columns="CPU", values="Irq", aggfunc="sum"
    ).T

    fig = px.imshow(pivot, color_continuous_scale="Viridis", labels={"color": "Irq"})
    fig.update_layout(showlegend=False)
    return fig


def power_figure(power: pd.DataFrame) -> go.Figure | None:
    if power is None or power.empty:
        return None
    fig = px.line(
        power,
        x="timestamp",
        y="watts",
        markers=True,
        labels={"timestamp": "Hour", "watts": "Watts"},
    )
    fig.update_layout(showlegend=False)
    return fig


def network_bar_figure(connections: pd.DataFrame) -> go.Figure | None:
    if connections is None or connections.empty:
        return None
    counts = connections.groupby("protocol").size().reset_index(name="count")
    fig = px.bar(
        counts,
        x="protocol",
        y="count",
        color="protocol",
        labels={"protocol": "Protocol", "count": "Connections"},
    )
    fig.update_layout(showlegend=False)
    return fig
