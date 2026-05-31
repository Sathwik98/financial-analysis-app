import streamlit as st
import pandas as pd
from utils.state import init_session_state, clear_data
from utils.rules_store import load_rules
from utils.settings_store import load_settings
from core.cleaner import clean
from core.categorizer import apply_rules

init_session_state()

st.title("📂 Upload Bank Statement")
st.markdown("Upload an Excel or CSV file containing your bank transactions.")

# Column alias dictionary for auto-detection
COLUMN_ALIASES = {
    "date": ["transaction date", "txn date", "value date", "post date", "date"],
    "description": ["narration", "particulars", "narrative", "details", "memo", "description", "transaction description", "remarks"],
    "debit": ["withdrawal", "debit amount", "dr amount", "out", "payment", "debit", "dr", "withdrawals"],
    "credit": ["deposit", "credit amount", "cr amount", "in", "receipt", "credit", "cr", "deposits"],
    "balance": ["running balance", "available balance", "closing balance", "balance", "bal"],
}

def detect_column(col_name: str, canonical: str) -> bool:
    """Return True if col_name matches any alias for the canonical field."""
    return col_name.strip().lower() in COLUMN_ALIASES[canonical]

def auto_map_columns(df_columns: list[str]) -> dict:
    """
    Try to auto-map DataFrame columns to canonical names.
    Returns dict like {"date": "Transaction Date", "description": "Narration", ...}
    Only includes keys where a match was found.
    """
    mapping = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        for col in df_columns:
            if col.strip().lower() in aliases:
                mapping[canonical] = col
                break
    return mapping


uploaded_file = st.file_uploader(
    "Choose a file",
    type=["xlsx", "xls", "csv"],
    help="Supports Excel (.xlsx, .xls) and CSV files",
)

if uploaded_file is not None:
    # Check if this is a new file (different from what's already loaded)
    if st.session_state.get("upload_filename") != uploaded_file.name:
        clear_data()
        st.session_state["upload_filename"] = uploaded_file.name

    # Read file
    try:
        if uploaded_file.name.endswith(".csv"):
            raw_df = pd.read_csv(uploaded_file, sep=None, engine="python", encoding_errors="replace")
        else:
            raw_df = pd.read_excel(uploaded_file)
        st.session_state["raw_df"] = raw_df
    except Exception as e:
        st.error(f"Could not read file: {e}")
        st.stop()

    st.success(f"Loaded **{uploaded_file.name}** — {len(raw_df)} rows, {len(raw_df.columns)} columns")

    # Show preview
    with st.expander("Preview raw data (first 5 rows)", expanded=False):
        st.dataframe(raw_df.head(), use_container_width=True)

    st.subheader("Column Mapping")
    st.markdown("Map your file's columns to the required fields:")

    auto_map = auto_map_columns(list(raw_df.columns))
    col_options = ["(not available)"] + list(raw_df.columns)

    col_a, col_b = st.columns(2)
    with col_a:
        date_col = st.selectbox(
            "Date column *",
            options=col_options,
            index=col_options.index(auto_map.get("date", "(not available)")),
            key="map_date",
        )
        desc_col = st.selectbox(
            "Description column *",
            options=col_options,
            index=col_options.index(auto_map.get("description", "(not available)")),
            key="map_desc",
        )
        debit_col = st.selectbox(
            "Debit / Withdrawal column *",
            options=col_options,
            index=col_options.index(auto_map.get("debit", "(not available)")),
            key="map_debit",
        )
    with col_b:
        credit_col = st.selectbox(
            "Credit / Deposit column *",
            options=col_options,
            index=col_options.index(auto_map.get("credit", "(not available)")),
            key="map_credit",
        )
        balance_col = st.selectbox(
            "Balance column (optional)",
            options=col_options,
            index=col_options.index(auto_map.get("balance", "(not available)")),
            key="map_balance",
        )

    # Build column_map
    column_map = {}
    if date_col != "(not available)":
        column_map["date"] = date_col
    if desc_col != "(not available)":
        column_map["description"] = desc_col
    if debit_col != "(not available)":
        column_map["debit"] = debit_col
    if credit_col != "(not available)":
        column_map["credit"] = credit_col
    if balance_col != "(not available)":
        column_map["balance"] = balance_col

    required_keys = {"date", "description", "debit", "credit"}
    missing = required_keys - set(column_map.keys())
    if missing:
        st.warning(f"Please map the required columns: {', '.join(sorted(missing))}")

    if not missing:
        if st.button("🚀 Process Statement", type="primary", use_container_width=True):
            with st.spinner("Cleaning and categorizing transactions..."):
                try:
                    clean_df = clean(raw_df, column_map)
                    st.session_state["clean_df"] = clean_df
                    st.session_state["column_map"] = column_map

                    rules = load_rules()
                    st.session_state["rules"] = rules
                    categorized_df = apply_rules(clean_df, rules)
                    st.session_state["categorized_df"] = categorized_df

                    st.session_state["_just_processed"] = len(categorized_df)
                    # Rerun so app.py rebuilds the sidebar with the full set of
                    # analysis pages now that data exists.
                    st.rerun()

                except ValueError as e:
                    st.error(f"Processing failed: {e}")
                except Exception as e:
                    st.error(f"Unexpected error: {e}")
                    raise

    # Show current state if data already processed
    if st.session_state.get("categorized_df") is not None:
        st.divider()
        processed_df = st.session_state["categorized_df"]

        # One-time celebratory message right after processing.
        just = st.session_state.pop("_just_processed", None)
        if just is not None:
            st.success(f"✅ Processed **{just}** transactions successfully!")
            cat_counts = processed_df["Category"].value_counts()
            uncategorized = int(cat_counts.get("Uncategorized", 0))
            st.info(
                f"{len(cat_counts)} distinct categories assigned · "
                f"{uncategorized} uncategorized."
            )
        else:
            st.success(
                f"Data already processed — {len(processed_df)} transactions loaded."
            )

        st.markdown("**Your analysis is ready.** Explore it below or via the sidebar.")
        st.page_link("pages/0_Dashboard.py", label="💰 Go to Dashboard", icon="💰")
