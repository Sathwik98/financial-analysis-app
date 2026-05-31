"""Daily view — daily spend trend, threshold status, drilldown + inline categorize."""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from utils.settings_store import load_settings
from utils.rules_store import get_all_categories
from core.analyzer import daily_totals
from views._charts import style_dark


def _threshold_status(spend, threshold, near_pct):
    if threshold <= 0:
        return "—"
    ratio = spend / threshold
    if ratio > 1.0:
        return "🔴 Crossed"
    if ratio >= near_pct:
        return "🟡 Near Limit"
    return "🟢 OK"


def render(df, currency: str) -> None:
    st.subheader("📅 Daily Spending")
    settings = load_settings()
    daily_threshold = float(settings.get("daily_threshold", 2000.0))
    near_pct = settings.get("near_limit_pct", 80) / 100.0

    months = ["All months"] + sorted(df["Month"].unique().tolist())
    selected = st.selectbox("Filter by month", months, key="daily_month_filter")
    month_filter = None if selected == "All months" else selected

    daily_df = daily_totals(df, month=month_filter)
    if daily_df.empty:
        st.info("No data for the selected period.")
        return

    crossed = int((daily_df["Total_Debit"] > daily_threshold).sum()) if daily_threshold > 0 else 0
    near = int(((daily_df["Total_Debit"] >= daily_threshold * near_pct) &
                (daily_df["Total_Debit"] <= daily_threshold)).sum()) if daily_threshold > 0 else 0
    c1, c2, c3 = st.columns(3)
    c1.metric("Days Analysed", len(daily_df))
    c2.metric("🔴 Days Over Limit", crossed)
    c3.metric("🟡 Days Near Limit", near)

    if daily_threshold > 0:
        marker_colors = ["#e74c3c" if v > daily_threshold else "#3498db"
                         for v in daily_df["Total_Debit"]]
    else:
        marker_colors = "#3498db"
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=daily_df["Date"].astype(str), y=daily_df["Total_Debit"],
                             mode="lines+markers", name="Daily Spend",
                             line=dict(color="#3498db"),
                             marker=dict(size=7, color=marker_colors),
                             hovertemplate="%{x}<br>" + currency + "%{y:,.2f}<extra></extra>"))
    if daily_threshold > 0:
        fig.add_hline(y=daily_threshold, line_dash="dash", line_color="red",
                      annotation_text=f"Threshold: {currency}{daily_threshold:,.0f}")
    style_dark(fig, title="Daily Spending Trend", xaxis_title="Date",
               yaxis_title=f"Amount ({currency})", height=350)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Daily Summary Table")
    disp = daily_df.copy()
    disp["Date"] = pd.to_datetime(disp["Date"]).dt.strftime("%d %b %Y")
    disp["Total_Debit"] = disp["Total_Debit"].apply(lambda x: f"{currency}{x:,.2f}")
    disp["Total_Credit"] = disp["Total_Credit"].apply(lambda x: f"{currency}{x:,.2f}")
    disp = disp.rename(columns={"Total_Debit": "Spent", "Total_Credit": "Received",
                                "Transaction_Count": "Txns", "Top_Category": "Top Category"})
    st.dataframe(disp, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("🏷️ Transactions & Inline Categorize")
    all_dates = sorted(daily_df["Date"].unique())
    sel_date = st.selectbox("Select a date", ["Select a date..."] + [str(d) for d in all_dates],
                            key="drilldown_date")
    if sel_date == "Select a date...":
        return

    selected_date = pd.Timestamp(sel_date).date()
    mask = df["Date"].dt.date == selected_date
    day_df = df[mask].copy()
    day_spend = float(day_df["Debit"].sum())
    status = _threshold_status(day_spend, daily_threshold, near_pct)
    st.markdown(f"**{sel_date}** — spent {currency}{day_spend:,.2f} | {status}")

    editable = day_df[["Description", "Category", "Debit", "Credit"]].copy()
    edited = st.data_editor(
        editable, use_container_width=True, hide_index=False, key="day_editor",
        disabled=["Description", "Debit", "Credit"],
        column_config={"Category": st.column_config.SelectboxColumn(
            "Category", options=get_all_categories())},
    )
    if st.button("Save category changes", type="primary"):
        changed = edited["Category"] != editable["Category"]
        idx = edited.index[changed]
        if len(idx) == 0:
            st.info("No changes to save.")
        else:
            full = st.session_state["categorized_df"]
            full.loc[idx, "Category"] = edited.loc[idx, "Category"]
            full.loc[idx, "Category_Source"] = "manual"
            st.session_state["categorized_df"] = full
            st.success(f"Updated {len(idx)} transaction(s).")
            st.rerun()
