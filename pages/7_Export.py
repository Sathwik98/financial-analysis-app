import streamlit as st
from utils.state import init_session_state
from utils.settings_store import load_settings
from core.analyzer import monthly_summary, category_totals
from core.exporter import to_excel, to_csv

init_session_state()

# Page guard
if "categorized_df" not in st.session_state or st.session_state["categorized_df"] is None:
    st.warning("Please upload and process a bank statement first.")
    st.page_link("pages/1_Upload.py", label="Go to Upload")
    st.stop()

st.title("📥 Export Data")
st.markdown("Download your analysed financial data.")

df = st.session_state["categorized_df"]
settings = load_settings()
filename_stem = st.session_state.get("upload_filename", "statement").replace(" ", "_").rsplit(".", 1)[0]

# Prepare data for export
monthly_df = monthly_summary(df)
expense_df, _ = category_totals(df)

st.subheader("Export Options")

col1, col2 = st.columns(2)

with col1:
    st.markdown("### 📊 Excel (Recommended)")
    st.markdown("3-sheet workbook with:")
    st.markdown("- **Transactions** — full categorized data")
    st.markdown("- **Monthly Summary** — income/expenses by month")
    st.markdown("- **Category Breakdown** — spending by category")

    with st.spinner("Preparing Excel..."):
        xl_bytes = to_excel(df, monthly_df, expense_df)

    st.download_button(
        label="⬇️ Download Excel",
        data=xl_bytes,
        file_name=f"{filename_stem}_analysis.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
        use_container_width=True,
    )

with col2:
    st.markdown("### 📄 CSV")
    st.markdown("Transactions only — flat file format:")
    st.markdown("- All categorized transactions")
    st.markdown("- Category and Category_Source columns included")
    st.markdown("&nbsp;")  # spacing

    csv_bytes = to_csv(df)

    st.download_button(
        label="⬇️ Download CSV",
        data=csv_bytes,
        file_name=f"{filename_stem}_transactions.csv",
        mime="text/csv",
        use_container_width=True,
    )

st.divider()
st.caption(f"Exporting {len(df)} transactions | {len(monthly_df)} months of data")
