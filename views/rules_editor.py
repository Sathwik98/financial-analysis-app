"""
views/rules_editor.py
Full-page Rules Editor view for the Personal Financial Analysis app.
"""

import json

import pandas as pd
import streamlit as st

from utils.rules_store import (
    USER_RULES_PATH,
    DEFAULT_RULES_PATH,
    get_all_categories,
    load_rules,
    save_user_rules,
)
from utils.state import has_data
from core.categorizer import recategorize


def render() -> None:
    # ── Back button ──────────────────────────────────────────────────────────
    if st.button("← Back to Dashboard"):
        del st.session_state["open_rules_editor"]
        st.rerun()

    # ── Page title ───────────────────────────────────────────────────────────
    st.title("📋 Rules Editor")

    # ── Search bar ───────────────────────────────────────────────────────────
    st.text_input("🔍 Search rules by keyword or category", key="rules_search")
    search_term = st.session_state.get("rules_search", "").strip().lower()

    # ── My Rules section ─────────────────────────────────────────────────────
    st.subheader("My Rules")

    # Load user rules only (not merged)
    if USER_RULES_PATH.exists():
        with open(USER_RULES_PATH, "r", encoding="utf-8") as f:
            user_rules: list[dict] = json.load(f)
    else:
        user_rules = []

    user_df = pd.DataFrame(user_rules, columns=["keyword", "category", "match_type", "priority"]) \
        if user_rules else pd.DataFrame(columns=["keyword", "category", "match_type", "priority"])

    # Compute mask and filtered view before the editor so both are accessible
    # in the save block below.
    if search_term:
        user_mask = (
            user_df["keyword"].str.lower().str.contains(search_term, na=False, regex=False)
            | user_df["category"].str.lower().str.contains(search_term, na=False, regex=False)
        )
        filtered_user_df = user_df[user_mask]
    else:
        user_mask = pd.Series([True] * len(user_df), index=user_df.index)
        filtered_user_df = user_df

    edited = st.data_editor(
        filtered_user_df,
        num_rows="dynamic",
        use_container_width=True,
        key="rules_editor_main",
        column_config={
            "category": st.column_config.SelectboxColumn(
                "category", options=get_all_categories()
            ),
            "match_type": st.column_config.SelectboxColumn(
                "match_type", options=["contains", "starts_with", "exact"]
            ),
        },
        column_order=["keyword", "category", "match_type", "priority"],
    )

    if st.button("Save Rules", type="primary", use_container_width=True):
        # Merge edited (filtered) rows back with the hidden (non-filtered) rows
        # so that saving while a search is active never deletes unseen rules.
        if search_term:
            hidden_df = user_df[~user_mask]
            merged_df = pd.concat([hidden_df, edited], ignore_index=True)
        else:
            merged_df = edited

        merged_df["priority"] = pd.to_numeric(merged_df["priority"], errors="coerce").fillna(999).astype(int)
        clean_rules = merged_df.dropna(subset=["keyword", "category"]).to_dict("records")
        save_user_rules(clean_rules)
        if has_data():
            st.session_state["categorized_df"] = recategorize(
                st.session_state["categorized_df"], load_rules()
            )
        st.success("Rules saved and applied.")
        st.rerun()

    # ── Default Rules section ────────────────────────────────────────────────
    with st.expander("Default Rules (170+)", expanded=False):
        if not DEFAULT_RULES_PATH.exists():
            st.warning("Default rules file not found.")
        else:
            with open(DEFAULT_RULES_PATH, "r", encoding="utf-8") as f:
                default_rules: list[dict] = json.load(f)

            default_df = (
                pd.DataFrame(default_rules, columns=["keyword", "category", "match_type", "priority"])
                if default_rules
                else pd.DataFrame(columns=["keyword", "category", "match_type", "priority"])
            )

            # Apply search filter
            if search_term:
                mask = (
                    default_df["keyword"].str.lower().str.contains(search_term, na=False, regex=False)
                    | default_df["category"].str.lower().str.contains(search_term, na=False, regex=False)
                )
                filtered_default_df = default_df[mask]
            else:
                filtered_default_df = default_df

            st.dataframe(
                filtered_default_df,
                use_container_width=True,
                column_order=["keyword", "category", "match_type", "priority"],
            )
