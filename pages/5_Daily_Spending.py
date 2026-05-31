import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from utils.state import init_session_state
from utils.settings_store import load_settings, save_settings
from core.analyzer import daily_totals

init_session_state()

# Page guard
if "categorized_df" not in st.session_state or st.session_state["categorized_df"] is None:
    st.warning("Please upload and process a bank statement first.")
    st.page_link("pages/1_Upload.py", label="Go to Upload")
    st.stop()

st.title("📅 Daily Spending")

df = st.session_state["categorized_df"]
settings = load_settings()
currency = settings.get("currency_symbol", "₹")

# Threshold settings in sidebar
st.sidebar.header("Threshold Settings")
daily_threshold = st.sidebar.number_input(
    f"Daily spending limit ({currency})",
    min_value=0.0,
    value=float(settings.get("daily_threshold", 2000.0)),
    step=100.0,
    format="%.2f",
    key="daily_threshold_input",
)
if st.sidebar.button("Save Threshold"):
    settings["daily_threshold"] = daily_threshold
    save_settings(settings)
    st.sidebar.success("Saved!")

near_limit_pct = settings.get("near_limit_pct", 80) / 100.0  # e.g. 0.80

# Month filter
months = ["All months"] + sorted(df["Month"].unique().tolist())
selected_month = st.selectbox("Filter by month", months, key="daily_month_filter")
month_filter = None if selected_month == "All months" else selected_month

daily_df = daily_totals(df, month=month_filter)

if daily_df.empty:
    st.info("No data for the selected period.")
    st.stop()

# Add threshold status column
def threshold_status(spend: float, threshold: float, near_pct: float) -> str:
    if threshold <= 0:
        return "—"
    ratio = spend / threshold
    if ratio > 1.0:
        return "🔴 Crossed"
    elif ratio >= near_pct:
        return "🟡 Near Limit"
    else:
        return "🟢 OK"

daily_df["Status"] = daily_df["Total_Debit"].apply(
    lambda x: threshold_status(x, daily_threshold, near_limit_pct)
)

# Summary stats
crossed_days = int((daily_df["Total_Debit"] > daily_threshold).sum()) if daily_threshold > 0 else 0
near_days = int(((daily_df["Total_Debit"] >= daily_threshold * near_limit_pct) &
                  (daily_df["Total_Debit"] <= daily_threshold)).sum()) if daily_threshold > 0 else 0

col1, col2, col3 = st.columns(3)
col1.metric("Days Analysed", len(daily_df))
col2.metric("🔴 Days Over Limit", crossed_days)
col3.metric("🟡 Days Near Limit", near_days)

# --- Insight callouts ---
biggest = daily_df.loc[daily_df["Total_Debit"].idxmax()]

# Longest current run of consecutive under-threshold days (from the end)
if daily_threshold > 0:
    under = (daily_df["Total_Debit"] <= daily_threshold).tolist()
    streak = 0
    for ok in reversed(under):
        if ok:
            streak += 1
        else:
            break
else:
    streak = 0

ins_a, ins_b = st.columns(2)
ins_a.warning(
    f"🔥 **Biggest spend day**\n\n"
    f"{biggest['Date']} — {currency}{biggest['Total_Debit']:,.0f} "
    f"across {int(biggest['Transaction_Count'])} transactions."
)
if daily_threshold > 0:
    if streak > 0:
        ins_b.success(
            f"✅ **Under-budget streak**\n\n"
            f"{streak} most recent day(s) stayed within your "
            f"{currency}{daily_threshold:,.0f} limit."
        )
    else:
        ins_b.error(
            f"📉 **No active streak**\n\n"
            f"Your most recent day exceeded the {currency}{daily_threshold:,.0f} limit."
        )

st.divider()

# Daily spend line chart with threshold line
# Color markers red on days that exceed the threshold.
if daily_threshold > 0:
    marker_colors = [
        "#e74c3c" if v > daily_threshold else "#3498db"
        for v in daily_df["Total_Debit"]
    ]
else:
    marker_colors = "#3498db"

fig = go.Figure()
fig.add_trace(go.Scatter(
    x=daily_df["Date"].astype(str),
    y=daily_df["Total_Debit"],
    mode="lines+markers",
    name="Daily Spend",
    line=dict(color="#3498db"),
    marker=dict(size=7, color=marker_colors),
    hovertemplate="%{x}<br>Spend: " + currency + "%{y:,.2f}<extra></extra>",
))
if daily_threshold > 0:
    fig.add_hline(
        y=daily_threshold,
        line_dash="dash",
        line_color="red",
        annotation_text=f"Threshold: {currency}{daily_threshold:,.0f}",
    )
fig.update_layout(
    title="Daily Spending Trend",
    xaxis_title="Date",
    yaxis_title=f"Amount ({currency})",
    height=350,
)
st.plotly_chart(fig, use_container_width=True)

# Daily table
st.subheader("Daily Summary Table")
display_df = daily_df.copy()
display_df["Date"] = pd.to_datetime(display_df["Date"]).dt.strftime("%d %b %Y")
display_df["Total_Debit"] = display_df["Total_Debit"].apply(lambda x: f"{currency}{x:,.2f}")
display_df["Total_Credit"] = display_df["Total_Credit"].apply(lambda x: f"{currency}{x:,.2f}")
display_df = display_df.rename(columns={
    "Total_Debit": "Spent",
    "Total_Credit": "Received",
    "Transaction_Count": "Txns",
    "Top_Category": "Top Category",
})
st.dataframe(display_df, use_container_width=True, hide_index=True)

# Drilldown: click to view day's transactions
st.divider()
st.subheader("Transaction Drilldown")

# Date selector for drilldown
all_dates = sorted(daily_df["Date"].unique())
str_dates = [str(d) for d in all_dates]
selected_date_str = st.selectbox("Select a date to view transactions", ["Select a date..."] + str_dates, key="drilldown_date")

if selected_date_str != "Select a date...":
    selected_date = pd.Timestamp(selected_date_str).date()
    day_df = df[df["Date"].dt.date == selected_date].copy()

    # Threshold alert for selected day
    day_spend = float(day_df["Debit"].sum())
    status = threshold_status(day_spend, daily_threshold, near_limit_pct)

    st.markdown(f"**{selected_date_str}** — Total spent: {currency}{day_spend:,.2f} | Status: {status}")
    if daily_threshold > 0 and day_spend > daily_threshold:
        diff = day_spend - daily_threshold
        st.error(f"Threshold exceeded by {currency}{diff:,.2f} (limit: {currency}{daily_threshold:,.2f})")

    # Show transactions for this day
    day_display = day_df[["Description", "Category", "Debit", "Credit", "Balance"]].copy()
    day_display["Debit"] = day_display["Debit"].apply(lambda x: f"{currency}{x:,.2f}" if x > 0 else "—")
    day_display["Credit"] = day_display["Credit"].apply(lambda x: f"{currency}{x:,.2f}" if x > 0 else "—")
    day_display["Balance"] = day_display["Balance"].apply(lambda x: f"{currency}{x:,.2f}")
    st.dataframe(day_display, use_container_width=True, hide_index=True)
