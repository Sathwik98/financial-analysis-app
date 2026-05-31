"""Settings & Rules — rendered inside the top-right ⚙️ popover."""

import streamlit as st
import pandas as pd

from utils.settings_store import load_settings, save_settings
from utils.rules_store import load_rules, save_user_rules, get_all_categories
from utils.state import has_data
from core.categorizer import recategorize


def _render_settings() -> None:
    settings = load_settings()
    st.text_input("Currency symbol", value=settings.get("currency_symbol", "₹"),
                  key="set_currency")
    st.number_input("Daily spending limit", min_value=0.0,
                    value=float(settings.get("daily_threshold", 2000.0)),
                    step=100.0, key="set_daily")
    st.slider("Near-limit warning (%)", min_value=50, max_value=100,
              value=int(settings.get("near_limit_pct", 80)), key="set_near")
    if st.button("Save settings", type="primary", use_container_width=True):
        settings["currency_symbol"] = st.session_state["set_currency"] or "₹"
        settings["daily_threshold"] = float(st.session_state["set_daily"])
        settings["near_limit_pct"] = int(st.session_state["set_near"])
        save_settings(settings)
        st.success("Saved.")
        st.rerun()


def _render_rules() -> None:
    st.caption("Edit keyword rules. Saving re-categorizes loaded data.")
    rules = load_rules()
    rules_df = pd.DataFrame(rules)[["keyword", "category", "match_type", "priority"]]
    edited = st.data_editor(
        rules_df, num_rows="dynamic", use_container_width=True, key="rules_editor",
        column_config={
            "category": st.column_config.SelectboxColumn("category", options=get_all_categories()),
            "match_type": st.column_config.SelectboxColumn(
                "match_type", options=["contains", "starts_with", "exact"]),
        },
    )
    if st.button("Save rules", type="primary", use_container_width=True):
        clean_rules = edited.dropna(subset=["keyword", "category"]).to_dict("records")
        for r in clean_rules:
            r["priority"] = int(r["priority"]) if pd.notna(r.get("priority")) else 999
        save_user_rules(clean_rules)
        if has_data():
            st.session_state["categorized_df"] = recategorize(
                st.session_state["categorized_df"], load_rules())
        st.success("Rules saved and applied.")
        st.rerun()


def render() -> None:
    with st.popover("⚙️ Settings & Rules", use_container_width=False):
        tab_settings, tab_rules = st.tabs(["Settings", "Rules"])
        with tab_settings:
            _render_settings()
        with tab_rules:
            _render_rules()
