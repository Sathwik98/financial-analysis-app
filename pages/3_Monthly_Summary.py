import streamlit as st
import plotly.graph_objects as go
from utils.state import init_session_state
from utils.settings_store import load_settings
from core.analyzer import monthly_summary
from core.insights import month_over_month

init_session_state()

# Page guard
if "categorized_df" not in st.session_state or st.session_state["categorized_df"] is None:
    st.warning("Please upload and process a bank statement first.")
    st.page_link("pages/1_Upload.py", label="Go to Upload")
    st.stop()

st.title("📊 Monthly Summary")

df = st.session_state["categorized_df"]
settings = load_settings()
currency = settings.get("currency_symbol", "₹")

summary_df = monthly_summary(df)

if summary_df.empty:
    st.info("No data available.")
    st.stop()

# KPI cards for totals across all months
total_income = summary_df["Income"].sum()
total_expenses = summary_df["Expenses"].sum()
total_savings = summary_df["Savings"].sum()
overall_rate = (total_savings / total_income * 100) if total_income > 0 else 0.0

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Income", f"{currency}{total_income:,.2f}")
col2.metric("Total Expenses", f"{currency}{total_expenses:,.2f}")
col3.metric("Net Savings", f"{currency}{total_savings:,.2f}", delta=f"{overall_rate:.1f}% rate")
col4.metric("Months", str(len(summary_df)))

# --- Insight callouts ---
if len(summary_df) >= 1:
    best = summary_df.loc[summary_df["Savings"].idxmax()]
    worst = summary_df.loc[summary_df["Savings"].idxmin()]
    avg_rate = summary_df["Savings_Rate"].mean()
    mom = month_over_month(summary_df)

    ins_cols = st.columns(3)
    ins_cols[0].success(
        f"🌟 **Best month: {best['Month']}**\n\n"
        f"Saved {currency}{best['Savings']:,.0f} ({best['Savings_Rate']:.0f}% rate)."
    )
    if worst["Savings"] < 0:
        ins_cols[1].error(
            f"⚠️ **Tightest month: {worst['Month']}**\n\n"
            f"Overspent by {currency}{abs(worst['Savings']):,.0f}."
        )
    else:
        ins_cols[1].warning(
            f"⚠️ **Tightest month: {worst['Month']}**\n\n"
            f"Saved only {currency}{worst['Savings']:,.0f} ({worst['Savings_Rate']:.0f}% rate)."
        )
    if mom["available"]:
        arrow = {"up": "🔺", "down": "🔻", "flat": "➖"}[mom["direction"]]
        ins_cols[2].info(
            f"{arrow} **Spending trend**\n\n"
            f"{mom['latest_month']} expenses are {abs(mom['pct_change']):.0f}% "
            f"{'higher' if mom['direction'] == 'up' else 'lower' if mom['direction'] == 'down' else 'about the same'} "
            f"than {mom['prev_month']}."
        )
    else:
        ins_cols[2].info(f"📊 **Avg savings rate**\n\n{avg_rate:.0f}% across all months.")

st.divider()

# Bar chart: Income vs Expenses by month
fig = go.Figure()
fig.add_trace(go.Bar(
    name="Income",
    x=summary_df["Month"],
    y=summary_df["Income"],
    marker_color="#2ecc71",
    text=[f"{currency}{v:,.0f}" for v in summary_df["Income"]],
    textposition="outside",
))
fig.add_trace(go.Bar(
    name="Expenses",
    x=summary_df["Month"],
    y=summary_df["Expenses"],
    marker_color="#e74c3c",
    text=[f"{currency}{v:,.0f}" for v in summary_df["Expenses"]],
    textposition="outside",
))
fig.update_layout(
    title="Income vs Expenses by Month",
    barmode="group",
    xaxis_title="Month",
    yaxis_title=f"Amount ({currency})",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    height=400,
)
st.plotly_chart(fig, use_container_width=True)

# Savings trend line chart
fig2 = go.Figure()
fig2.add_trace(go.Scatter(
    x=summary_df["Month"],
    y=summary_df["Savings"],
    mode="lines+markers",
    name="Net Savings",
    line=dict(color="#3498db", width=2),
    marker=dict(size=8),
    text=[f"{currency}{v:,.0f}" for v in summary_df["Savings"]],
    hovertemplate="%{x}<br>Savings: %{text}<extra></extra>",
))
fig2.add_hline(y=0, line_dash="dash", line_color="gray", annotation_text="Break even")
# Highlight best & worst months
if len(summary_df) >= 1:
    _best = summary_df.loc[summary_df["Savings"].idxmax()]
    _worst = summary_df.loc[summary_df["Savings"].idxmin()]
    fig2.add_trace(go.Scatter(
        x=[_best["Month"]], y=[_best["Savings"]],
        mode="markers+text", name="Best",
        marker=dict(size=14, color="#2ecc71", symbol="star"),
        text=["Best"], textposition="top center",
        hovertemplate=f"Best: {currency}{_best['Savings']:,.0f}<extra></extra>",
    ))
    if _worst["Month"] != _best["Month"]:
        fig2.add_trace(go.Scatter(
            x=[_worst["Month"]], y=[_worst["Savings"]],
            mode="markers+text", name="Worst",
            marker=dict(size=14, color="#e74c3c", symbol="x"),
            text=["Worst"], textposition="bottom center",
            hovertemplate=f"Worst: {currency}{_worst['Savings']:,.0f}<extra></extra>",
        ))
fig2.update_layout(
    title="Savings Trend",
    xaxis_title="Month",
    yaxis_title=f"Savings ({currency})",
    height=300,
)
st.plotly_chart(fig2, use_container_width=True)

# Summary table
st.subheader("Month-by-Month Breakdown")
display_df = summary_df.copy()
for col in ["Income", "Expenses", "Savings"]:
    display_df[col] = display_df[col].apply(lambda x: f"{currency}{x:,.2f}")
display_df["Savings_Rate"] = display_df["Savings_Rate"].apply(lambda x: f"{x:.1f}%")
display_df = display_df.rename(columns={
    "Transaction_Count": "Txns",
    "Savings_Rate": "Savings Rate",
})
st.dataframe(display_df, use_container_width=True, hide_index=True)
