"""Export view — Excel (3-sheet) and CSV downloads."""

import streamlit as st

from core.analyzer import monthly_summary, category_totals
from core.exporter import to_excel, to_csv


def render(df) -> None:
    st.subheader("📥 Export Data")
    st.caption("Download your analysed financial data.")

    filename_stem = (st.session_state.get("upload_filename", "statement")
                     .replace(" ", "_").rsplit(".", 1)[0])
    monthly_df = monthly_summary(df)
    expense_df, _ = category_totals(df)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### 📊 Excel (Recommended)")
        st.markdown("- **Transactions** — full categorized data\n"
                    "- **Monthly Summary**\n- **Category Breakdown**")
        with st.spinner("Preparing Excel..."):
            xl_bytes = to_excel(df, monthly_df, expense_df)
        st.download_button("⬇️ Download Excel", data=xl_bytes,
                           file_name=f"{filename_stem}_analysis.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           type="primary", use_container_width=True)
    with col2:
        st.markdown("### 📄 CSV")
        st.markdown("- All categorized transactions\n- Category + Category_Source columns")
        st.download_button("⬇️ Download CSV", data=to_csv(df),
                           file_name=f"{filename_stem}_transactions.csv",
                           mime="text/csv", use_container_width=True)

    st.divider()
    st.caption(f"Exporting {len(df)} transactions | {len(monthly_df)} months of data")
