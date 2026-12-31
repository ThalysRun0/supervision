from __future__ import annotations

import streamlit as st

from monitor.config import AppConfig
from monitor.runtime import Services, build_services

# Shared widget keys (dashboard reads mode/interval before the widgets render).
KEY_MODE = "mode"
KEY_REFRESH_MINUTES = "refresh_minutes"
KEY_REPORT_FILE = "report_file"

MODE_LIVE = "🌀 Live"
MODE_LOAD = "📂 Load past"


def init_session(cfg: AppConfig) -> None:
    if KEY_MODE not in st.session_state:
        st.session_state[KEY_MODE] = MODE_LIVE
    if KEY_REFRESH_MINUTES not in st.session_state:
        st.session_state[KEY_REFRESH_MINUTES] = cfg.refresh_minutes_default
    # NOTE: KEY_REPORT_FILE is intentionally not pre-seeded. The Load-past
    # selectbox owns its value; pre-setting it to None can conflict with a
    # non-empty options list in current Streamlit versions.

    if "refresh_requested" not in st.session_state:
        st.session_state["refresh_requested"] = False
    if "auto_tick" not in st.session_state:
        st.session_state["auto_tick"] = False
    if "last_auto_count" not in st.session_state:
        st.session_state["last_auto_count"] = 0

    # Stateful services survive reruns (CPU cache, RAPL baseline, power history).
    if "services" not in st.session_state:
        st.session_state["services"] = build_services(cfg)
    if "snapshot" not in st.session_state:
        st.session_state["snapshot"] = None


def get_services() -> Services:
    return st.session_state["services"]


def request_refresh() -> None:
    """Button on_click callback: runs before the script rerun."""
    st.session_state["refresh_requested"] = True
