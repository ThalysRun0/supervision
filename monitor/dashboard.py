from __future__ import annotations

import streamlit as st
from streamlit_autorefresh import st_autorefresh

from monitor.config import ConfigError, load_config
from monitor.refresh import refresh_all
from monitor.reports.csv_report import ReportError, load_report
from monitor.state import (
    KEY_MODE,
    KEY_REFRESH_MINUTES,
    init_session,
    request_refresh,
)
from monitor.ui.panels import (
    LIVE_MODE,
    LOAD_MODE,
    render_control_column,
    render_events_section,
    render_irq_panel,
    render_network_panel,
    render_power_panel,
    render_process_panel,
)


def _setup_autorefresh() -> None:
    """Arm the auto-refresh timer and translate a count change into one tick."""
    if (
        st.session_state[KEY_MODE] == LIVE_MODE
        and int(st.session_state[KEY_REFRESH_MINUTES]) > 0
    ):
        count = st_autorefresh(
            interval=int(st.session_state[KEY_REFRESH_MINUTES]) * 60 * 1000,
            key="auto-refresh",
        )
        # Headless/test runs (and the first mount) may return None.
        count = int(count or 0)
        if count > st.session_state["last_auto_count"]:
            st.session_state["auto_tick"] = True
            st.session_state["last_auto_count"] = count


def _maybe_refresh(cfg) -> None:
    """Collect exactly once when: first run, Refresh click, or auto tick."""
    reason: str | None = None
    if st.session_state.snapshot is None:
        reason = "initial"
    if st.session_state.pop("refresh_requested", False):
        reason = "manual"
    if st.session_state.pop("auto_tick", False):
        reason = reason or "auto"

    if reason is not None:
        with st.spinner("Collecting system signals…"):
            st.session_state.snapshot = refresh_all(
                cfg, st.session_state.services
            )


def _connected_pids(connections) -> set[int]:
    if connections is None or connections.empty or "pid" not in connections.columns:
        return set()
    return set(connections["pid"].dropna().astype(int).tolist())


def run_dashboard() -> None:
    st.set_page_config(page_title="Linux Analyse", layout="wide")

    try:
        cfg = load_config()
    except ConfigError as exc:
        st.error(f"Configuration error: {exc}")
        st.stop()
        return

    init_session(cfg)
    _setup_autorefresh()
    _maybe_refresh(cfg)

    st.title("🪵 Logs and other Linux system analyze")

    snapshot = st.session_state.snapshot
    connected_pids = _connected_pids(snapshot.connections)

    col1, col2, col3, col4, col5 = st.columns([1, 1, 1, 1, 1])

    with col1:
        mode, selected_report = render_control_column(
            snapshot.events, request_refresh
        )
    with col2:
        render_power_panel(snapshot.power)
    with col3:
        render_network_panel(snapshot.connections)
    with col4:
        render_process_panel(
            snapshot.processes,
            connected_pids,
            threshold_default=cfg.proc_threshold_default,
        )
    with col5:
        render_irq_panel(snapshot.irqs, top_n=cfg.irq_top_n)

    # In "Load past" mode show the chosen CSV in the events section only.
    if mode == LOAD_MODE and selected_report:
        try:
            events_view = load_report(selected_report)
        except (ReportError, FileNotFoundError) as exc:
            st.error(f"Could not load report: {exc}")
            events_view = snapshot.events
    else:
        events_view = snapshot.events

    render_events_section(events_view, cfg.keywords)
