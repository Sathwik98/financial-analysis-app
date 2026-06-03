"""
app.py — Personal Finance Analyser shell.

Dark-mode single page: a Netflix-style header (title + ⚙️ Settings & Rules popover)
over four sections. Before a statement is processed only the Upload section renders;
afterwards all four appear. After processing, the app auto-lands on Insights.
"""

import streamlit as st

from utils.state import init_session_state, has_data
from utils.settings_store import load_settings
from views import upload, insights, daily, export, settings_rules, rules_editor

st.set_page_config(page_title="Personal Finance Analyser", page_icon="💰",
                   layout="wide")

init_session_state()

# --- Header bar (title left, theme toggle + gear right) ---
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

if st.session_state.get("open_rules_editor"):
    rules_editor.render()
    st.stop()

currency = load_settings().get("currency_symbol", "₹")

SECTIONS = ["📂 Upload", "✨ Insights & Categories", "📅 Daily", "📥 Export"]

if not has_data():
    # Locked state: force nav to Upload and only show that section.
    st.session_state["nav"] = "📂 Upload"
    st.segmented_control("Section", ["📂 Upload"], key="nav",
                         label_visibility="collapsed")
    upload.render()
else:
    df = st.session_state["categorized_df"]

    # Auto-land: pop the post-process marker and set nav BEFORE the widget
    # is instantiated (cannot mutate a widget key after instantiation).
    just = st.session_state.pop("_just_processed", None)
    if just is not None:
        st.session_state["nav"] = "✨ Insights & Categories"
        st.success(f"✅ Processed {just} transactions. Explore the sections below.")

    nav = st.segmented_control("Section", SECTIONS, key="nav",
                               label_visibility="collapsed")

    if nav == "📂 Upload":
        upload.render()
    elif nav == "📅 Daily":
        daily.render(df, currency)
    elif nav == "📥 Export":
        export.render(df)
    else:
        # Insights & Categories, or None on first render → safe default
        insights.render(df, currency)
