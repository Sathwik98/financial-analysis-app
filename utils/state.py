"""
utils/state.py
Manages Streamlit session state for the Personal Financial Analysis app.
"""

import streamlit as st

SESSION_KEYS = [
    "raw_df",           # pd.DataFrame — raw uploaded data
    "column_map",       # dict — maps canonical names to actual column names
    "clean_df",         # pd.DataFrame — cleaned data
    "categorized_df",   # pd.DataFrame — cleaned + categorized data
    "rules",            # list[dict] — loaded rules (default + user merged)
    "daily_threshold",  # float — daily spending limit
    "selected_date",    # date | None — date selected for drilldown
    "upload_filename",  # str — name of uploaded file
]


def init_session_state() -> None:
    """Initialize all session keys to None if not present."""
    for key in SESSION_KEYS:
        if key not in st.session_state:
            st.session_state[key] = None
    if "nav" not in st.session_state:
        st.session_state["nav"] = "📂 Upload"


def has_data() -> bool:
    """Return True if categorized_df is in session_state and is not None."""
    return (
        "categorized_df" in st.session_state
        and st.session_state["categorized_df"] is not None
    )


def clear_data() -> None:
    """Set all SESSION_KEYS to None in session_state."""
    for key in SESSION_KEYS:
        st.session_state[key] = None
