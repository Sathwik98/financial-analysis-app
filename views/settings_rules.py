"""Settings & Rules — rendered inside the top-right ⚙️ popover."""

import streamlit as st

from utils.settings_store import load_settings, save_settings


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
    st.caption("Click below to open the full-page rules editor.")
    if st.button("Open Rules Editor →", type="primary", use_container_width=True):
        st.session_state["open_rules_editor"] = True
        st.rerun()


def render() -> None:
    with st.popover("⚙️ Settings & Rules", use_container_width=False):
        tab_settings, tab_rules = st.tabs(["Settings", "Rules"])
        with tab_settings:
            _render_settings()
        with tab_rules:
            _render_rules()
