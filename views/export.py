"""Export view — Excel (3-sheet) and CSV downloads."""

import streamlit as st

from core.analyzer import monthly_summary, category_totals
from core.exporter import to_excel, to_csv


def render(df) -> None:
    st.markdown("**Export**")

    filename_stem = (st.session_state.get("upload_filename", "statement")
                     .replace(" ", "_").rsplit(".", 1)[0])
    monthly_df = monthly_summary(df)
    expense_df, _ = category_totals(df)

    st.caption(f"{len(df):,} transactions · {len(monthly_df)} months of data")

    col1, col2 = st.columns(2)

    with col1:
        with st.container(border=True):
            st.markdown("**Excel Workbook**")
            st.caption("3 sheets: Transactions · Monthly Summary · Category Breakdown")
            with st.spinner("Building…"):
                xl_bytes = to_excel(df, monthly_df, expense_df)
            st.download_button(
                "Download Excel",
                data=xl_bytes,
                file_name=f"{filename_stem}_analysis.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary",
                use_container_width=True,
            )

    with col2:
        with st.container(border=True):
            st.markdown("**CSV**")
            st.caption("All transactions · Category and Category_Source columns · plain text")
            st.download_button(
                "Download CSV",
                data=to_csv(df),
                file_name=f"{filename_stem}_transactions.csv",
                mime="text/csv",
                type="secondary",
                use_container_width=True,
            )

    st.divider()
    st.caption(f"Exporting {len(df):,} transactions | {len(monthly_df)} months of data")
