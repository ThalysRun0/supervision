from __future__ import annotations

import pandas as pd
import psutil
import streamlit as st

from monitor.analysis.categorize import add_categories
from monitor.reports import csv_report
from monitor.state import KEY_MODE, KEY_REFRESH_MINUTES, KEY_REPORT_FILE
from monitor.ui import charts

LIVE_MODE = "🌀 Live"
LOAD_MODE = "📂 Load past"


# --------------------------------------------------------------------------- #
# Column 1: actions + mode + refresh + report picker
# --------------------------------------------------------------------------- #
def render_control_column(live_events: pd.DataFrame, on_refresh) -> tuple[str, str | None]:
    if st.button(label="💾 Persist", use_container_width=True):
        if live_events is None or live_events.empty:
            st.warning("No events to persist yet.")
        else:
            path = csv_report.save_events_report(live_events)
            st.toast(f"✅ Saved report under : `{path}`")

    # on_click runs BEFORE the script rerun, so the refresh flag is visible to
    # the top-of-script refresh decision (see dashboard.py).
    st.button("🔄 Refresh now", on_click=on_refresh, use_container_width=True)

    mode = st.radio(
        label="mode",
        options=[LIVE_MODE, LOAD_MODE],
        key=KEY_MODE,
        label_visibility="hidden",
    )

    selected_report: str | None = None
    if mode == LIVE_MODE:
        st.slider(
            label="⏱ Automatic refresh (minutes)",
            min_value=0,
            max_value=30,
            key=KEY_REFRESH_MINUTES,
        )
    else:
        files = csv_report.list_reports()
        if files:
            selected_report = st.selectbox(
                "Select existing CSV file :", files, key=KEY_REPORT_FILE
            )
        else:
            st.warning("No files found in folder 'logs/'")

    return mode, selected_report


# --------------------------------------------------------------------------- #
# Column 2: power
# --------------------------------------------------------------------------- #
def render_power_panel(power: pd.DataFrame) -> None:
    latest: object = "—"
    if power is not None and not power.empty and "watts" in power.columns:
        latest = power["watts"].iloc[-1]

    with st.expander(f"⚡ CPU consumption (W) : {latest}", expanded=True):
        fig = charts.power_figure(power)
        if fig is None:
            st.info("CPU data consumption not yet available")
        else:
            st.plotly_chart(fig, use_container_width=True)


# --------------------------------------------------------------------------- #
# Column 3: network
# --------------------------------------------------------------------------- #
def render_network_panel(connections: pd.DataFrame) -> None:
    count = 0 if connections is None or connections.empty else len(connections)
    with st.expander(f"📡 Active connexions : {count}", expanded=True):
        fig = charts.network_bar_figure(connections)
        if fig is None:
            st.info("No active connexion regarding YAML parameters")
        else:
            st.plotly_chart(fig, use_container_width=True)

    with st.expander("List", expanded=False):
        st.dataframe(connections, use_container_width=True)


# --------------------------------------------------------------------------- #
# Column 4: processes
# --------------------------------------------------------------------------- #
def render_process_panel(
    processes: pd.DataFrame,
    connected_pids: set[int],
    threshold_default: int = 50,
) -> None:
    count = 0 if processes is None or processes.empty else len(processes)
    with st.expander(f"🧠 Active processes : {count}", expanded=True):
        threshold = st.slider(
            "Threshold CPU/RAM intensivity %", 0, 100, threshold_default
        )
        if processes is not None and not processes.empty:
            # Compute total RAM once per render, not once per process row.
            total_mem_mb = psutil.virtual_memory().total / (1024 * 1024)
            categorized = add_categories(
                processes, connected_pids, threshold, total_mem_mb
            )
            fig = charts.process_categories_figure(categorized)
            if fig is not None:
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No process data available")

    with st.expander("List", expanded=False):
        st.dataframe(processes, use_container_width=True)


# --------------------------------------------------------------------------- #
# Column 5: IRQ heatmap
# --------------------------------------------------------------------------- #
def render_irq_panel(irqs: pd.DataFrame, top_n: int = 10) -> None:
    with st.expander("🧭 IRQs heatmap", expanded=True):
        fig = charts.irq_heatmap_figure(irqs, top_n=top_n)
        if fig is None:
            st.info("No IRQ data available")
        else:
            st.plotly_chart(fig, use_container_width=True)


# --------------------------------------------------------------------------- #
# Bottom: events / logs
# --------------------------------------------------------------------------- #
def render_events_section(events: pd.DataFrame, keywords: list[str]) -> None:
    if events is None or events.empty or "source" not in events.columns:
        st.warning("No weak signal detected")
        return

    with st.expander("🔍 Data filter", expanded=False):
        sources = st.multiselect(
            "Sources",
            options=list(events["source"].unique()),
            default=list(events["source"].unique()),
        )
        chosen_keywords = st.multiselect(
            "Keywords", options=keywords, default=list(keywords)
        )

    # Imported here to avoid a module-level cycle risk; it is a pure function.
    from monitor.analysis.filtering import filter_events

    filtered = filter_events(events, sources, chosen_keywords)

    st.subheader("📊 Event Histogram")
    fig = charts.events_histogram(filtered)
    if fig is not None:
        st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        filtered.sort_values("timestamp", ascending=False),
        use_container_width=True,
    )
