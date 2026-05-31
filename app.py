"""
app.py — Entry point / router for the Personal Finance Analyser.

Uses programmatic navigation (st.navigation) so that BEFORE a statement is
uploaded the sidebar shows only the Upload page. Once a statement has been
processed, the full set of analysis pages appears.
"""

import streamlit as st

from utils.state import init_session_state, has_data

st.set_page_config(
    page_title="Personal Finance Analyser",
    page_icon="💰",
    layout="wide",
)

init_session_state()

# Always-available entry page
upload = st.Page("pages/1_Upload.py", title="Upload", icon="📂")

if has_data():
    pages = [
        st.Page("pages/0_Dashboard.py", title="Dashboard", icon="💰", default=True),
        upload,
        st.Page("pages/2_Categorize.py", title="Categorize", icon="🏷️"),
        st.Page("pages/3_Monthly_Summary.py", title="Monthly Summary", icon="📊"),
        st.Page("pages/4_Category_Breakdown.py", title="Category Breakdown", icon="🥧"),
        st.Page("pages/5_Daily_Spending.py", title="Daily Spending", icon="📅"),
        st.Page("pages/6_Rules_Manager.py", title="Rules Manager", icon="⚙️"),
        st.Page("pages/7_Export.py", title="Export", icon="📥"),
    ]
else:
    # No data yet — only the Upload page is reachable.
    pages = [upload]

st.navigation(pages).run()
