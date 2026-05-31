"""Upload view — read a CSV/Excel statement, map columns, clean + categorize."""

import streamlit as st
import pandas as pd

from utils.state import clear_data
from utils.rules_store import load_rules
from core.cleaner import clean
from core.categorizer import apply_rules

COLUMN_ALIASES = {
    "date": ["transaction date", "txn date", "value date", "post date", "date"],
    "description": ["narration", "particulars", "narrative", "details", "memo",
                    "description", "transaction description", "remarks"],
    "debit": ["withdrawal", "debit amount", "dr amount", "out", "payment",
              "debit", "dr", "withdrawals"],
    "credit": ["deposit", "credit amount", "cr amount", "in", "receipt",
               "credit", "cr", "deposits"],
    "balance": ["running balance", "available balance", "closing balance",
                "balance", "bal"],
}


def auto_map_columns(df_columns: list[str]) -> dict:
    mapping = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        for col in df_columns:
            if col.strip().lower() in aliases:
                mapping[canonical] = col
                break
    return mapping


def render() -> None:
    st.subheader("📂 Upload Bank Statement")
    st.caption("Upload a CSV or Excel file containing your bank transactions.")

    uploaded_file = st.file_uploader(
        "Choose a file", type=["csv", "xlsx", "xls"],
        help="Supports CSV and Excel (.xlsx, .xls) files",
    )
    if uploaded_file is None:
        return

    if st.session_state.get("upload_filename") != uploaded_file.name:
        clear_data()
        st.session_state["upload_filename"] = uploaded_file.name

    try:
        if uploaded_file.name.lower().endswith(".csv"):
            raw_df = pd.read_csv(uploaded_file, sep=None, engine="python",
                                 encoding_errors="replace")
        else:
            raw_df = pd.read_excel(uploaded_file)
        st.session_state["raw_df"] = raw_df
    except Exception as e:
        st.error(f"Could not read file: {e}")
        return

    st.success(f"Loaded **{uploaded_file.name}** — {len(raw_df)} rows, "
               f"{len(raw_df.columns)} columns")

    with st.expander("Preview raw data (first 5 rows)", expanded=False):
        st.dataframe(raw_df.head(), use_container_width=True)

    st.markdown("##### Column Mapping")
    auto_map = auto_map_columns(list(raw_df.columns))
    col_options = ["(not available)"] + list(raw_df.columns)

    def _idx(key):
        return col_options.index(auto_map.get(key, "(not available)"))

    col_a, col_b = st.columns(2)
    with col_a:
        date_col = st.selectbox("Date column *", col_options, index=_idx("date"), key="map_date")
        desc_col = st.selectbox("Description column *", col_options, index=_idx("description"), key="map_desc")
        debit_col = st.selectbox("Debit / Withdrawal column *", col_options, index=_idx("debit"), key="map_debit")
    with col_b:
        credit_col = st.selectbox("Credit / Deposit column *", col_options, index=_idx("credit"), key="map_credit")
        balance_col = st.selectbox("Balance column (optional)", col_options, index=_idx("balance"), key="map_balance")

    column_map = {}
    for key, val in [("date", date_col), ("description", desc_col),
                     ("debit", debit_col), ("credit", credit_col),
                     ("balance", balance_col)]:
        if val != "(not available)":
            column_map[key] = val

    missing = {"date", "description", "debit", "credit"} - set(column_map.keys())
    if missing:
        st.warning(f"Please map the required columns: {', '.join(sorted(missing))}")
        return

    if st.button("🚀 Process Statement", type="primary", use_container_width=True):
        with st.spinner("Cleaning and categorizing transactions..."):
            try:
                clean_df = clean(raw_df, column_map)
                st.session_state["clean_df"] = clean_df
                st.session_state["column_map"] = column_map
                rules = load_rules()
                st.session_state["rules"] = rules
                st.session_state["categorized_df"] = apply_rules(clean_df, rules)
                st.session_state["_just_processed"] = len(st.session_state["categorized_df"])
                st.rerun()
            except ValueError as e:
                st.error(f"Processing failed: {e}")
            except Exception as e:
                st.error(f"Unexpected error: {e}")
                raise
