"""Streamlit entry point.

Run with:  streamlit run app.py
All application logic lives in the `monitor` package.
"""

from monitor.dashboard import run_dashboard

run_dashboard()
