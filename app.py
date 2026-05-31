"""
app.py — Personal Finance Analyser shell.

Dark-mode single page: a Netflix-style header (title + ⚙️ Settings & Rules
popover) over four tabs. Before a statement is processed only the Upload tab
renders; afterwards all four appear.
"""

import streamlit as st

from utils.state import init_session_state, has_data
from utils.settings_store import load_settings
from views import upload, insights, daily, export, settings_rules

st.set_page_config(page_title="Personal Finance Analyser", page_icon="💰",
                   layout="wide")

init_session_state()

# --- Header bar (title left, gear right) ---
left, right = st.columns([6, 2])
with left:
    st.title("💰 Personal Finance Analyser")
    filename = st.session_state.get("upload_filename")
    if filename and has_data():
        st.caption(f"Analysing: **{filename}**")
with right:
    st.write("")
    settings_rules.render()

st.divider()

currency = load_settings().get("currency_symbol", "₹")

if not has_data():
    # Locked state: only Upload is usable.
    (tab_upload,) = st.tabs(["📂 Upload"])
    with tab_upload:
        upload.render()
else:
    df = st.session_state["categorized_df"]
    just = st.session_state.pop("_just_processed", None)
    if just is not None:
        st.success(f"✅ Processed {just} transactions. Explore the tabs below.")
    tab_upload, tab_insights, tab_daily, tab_export = st.tabs(
        ["📂 Upload", "✨ Insights & Categories", "📅 Daily", "📥 Export"])
    with tab_upload:
        upload.render()
    with tab_insights:
        insights.render(df, currency)
    with tab_daily:
        daily.render(df, currency)
    with tab_export:
        export.render(df)
