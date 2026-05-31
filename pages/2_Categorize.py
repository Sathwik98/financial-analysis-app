import streamlit as st
import pandas as pd
from utils.state import init_session_state
from utils.rules_store import get_all_categories
from utils.settings_store import load_settings

init_session_state()

# Page guard
if "categorized_df" not in st.session_state or st.session_state["categorized_df"] is None:
    st.warning("Please upload and process a bank statement first.")
    st.page_link("pages/1_Upload.py", label="Go to Upload")
    st.stop()

st.title("🏷️ Categorize Transactions")

df = st.session_state["categorized_df"].copy()
settings = load_settings()
currency = settings.get("currency_symbol", "₹")
all_categories = get_all_categories()

# Filters
st.subheader("Filters")
filter_cols = st.columns(3)

with filter_cols[0]:
    months = ["All"] + sorted(df["Month"].unique().tolist())
    selected_month = st.selectbox("Month", months, key="cat_month_filter")

with filter_cols[1]:
    categories = ["All"] + sorted(df["Category"].unique().tolist())
    selected_category = st.selectbox("Category", categories, key="cat_category_filter")

with filter_cols[2]:
    source_options = ["All", "rule", "manual", "uncategorized"]
    selected_source = st.selectbox("Source", source_options, key="cat_source_filter")

# Apply filters
filtered = df.copy()
if selected_month != "All":
    filtered = filtered[filtered["Month"] == selected_month]
if selected_category != "All":
    filtered = filtered[filtered["Category"] == selected_category]
if selected_source != "All":
    filtered = filtered[filtered["Category_Source"] == selected_source]

st.caption(f"Showing {len(filtered)} of {len(df)} transactions")

# Display editable table
st.subheader("Transactions")
st.markdown("Select rows and use the category editor below to update categories.")

# Show the transactions table
display_cols = ["Date", "Description", "Debit", "Credit", "Amount", "Category", "Category_Source"]
available_cols = [c for c in display_cols if c in filtered.columns]

# Format for display
display_df = filtered[available_cols].copy()
display_df["Date"] = display_df["Date"].dt.strftime("%d %b %Y")
display_df["Debit"] = display_df["Debit"].apply(lambda x: f"{currency}{x:,.2f}" if x > 0 else "—")
display_df["Credit"] = display_df["Credit"].apply(lambda x: f"{currency}{x:,.2f}" if x > 0 else "—")
display_df["Amount"] = display_df["Amount"].apply(lambda x: f"{currency}{x:,.2f}")

st.dataframe(display_df, use_container_width=True, height=400)

# Category editor
st.divider()
st.subheader("Update Category")

# Find transactions by description substring
with st.form("category_update_form"):
    search_term = st.text_input(
        "Search description (updates ALL matching transactions)",
        placeholder="e.g. AMAZON, NETFLIX",
    )
    new_category = st.selectbox("New Category", all_categories)
    submitted = st.form_submit_button("Update Category", type="primary")

    if submitted:
        if not search_term.strip():
            st.error("Please enter a search term.")
        else:
            # Apply to full df (not just filtered view)
            full_df = st.session_state["categorized_df"]
            mask = full_df["Description"].str.upper().str.contains(
                search_term.strip().upper(), regex=False, na=False
            )
            count = int(mask.sum())
            if count == 0:
                st.warning(f"No transactions found matching '{search_term}'.")
            else:
                full_df = full_df.copy()
                full_df.loc[mask, "Category"] = new_category
                full_df.loc[mask, "Category_Source"] = "manual"
                st.session_state["categorized_df"] = full_df
                st.success(f"Updated {count} transaction(s) to '{new_category}'.")
                st.rerun()

# Stats
st.divider()
st.subheader("Category Summary")
cat_counts = df["Category"].value_counts().reset_index()
cat_counts.columns = ["Category", "Count"]
manual_count = int((df["Category_Source"] == "manual").sum())
st.caption(f"Manual overrides: {manual_count}")
st.dataframe(cat_counts, use_container_width=True, height=300)
