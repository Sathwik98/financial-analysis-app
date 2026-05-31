import streamlit as st
import plotly.graph_objects as go

from utils.state import init_session_state, has_data
from utils.settings_store import load_settings
from core.analyzer import kpi_metrics, monthly_summary
from core.insights import savings_health, headline_insights

init_session_state()

# Page guard (redundant with nav gating, kept as insurance against deep links)
if not has_data():
    st.info("Upload a bank statement to get started.")
    st.page_link("pages/1_Upload.py", label="📂 Go to Upload", icon="📂")
    st.stop()

df = st.session_state["categorized_df"]
settings = load_settings()
currency = settings.get("currency_symbol", "₹")
filename = st.session_state.get("upload_filename", "")

st.title("💰 Personal Finance Analyser")
if filename:
    st.caption(f"Analysing: **{filename}**")

kpis = kpi_metrics(df)

# --- KPI cards row ---
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(label="Total Income", value=f"{currency}{kpis['total_income']:,.2f}")

with col2:
    st.metric(label="Total Expenses", value=f"{currency}{kpis['total_expenses']:,.2f}")

with col3:
    delta_color = "normal" if kpis["net_savings"] >= 0 else "inverse"
    st.metric(
        label="Net Savings",
        value=f"{currency}{kpis['net_savings']:,.2f}",
        delta=f"{kpis['savings_rate_pct']:.1f}% savings rate",
        delta_color=delta_color,
    )

with col4:
    st.metric(
        label="Transactions",
        value=f"{kpis['transaction_count']:,}",
        delta=f"{kpis['months_covered']} month(s) covered",
        delta_color="off",
    )

# --- Savings health progress bar ---
health = savings_health(kpis)
st.markdown(
    f"#### {health['emoji']} Savings health: **{health['label']}** "
    f"({health['rate']:.1f}% rate)"
)
st.progress(health["progress"])

st.divider()

# --- Insights row ---
st.subheader("✨ Insights")
insights = headline_insights(df, currency=currency)
if insights:
    tone_renderer = {
        "good": st.success,
        "warn": st.warning,
        "bad": st.error,
        "info": st.info,
    }
    insight_cols = st.columns(min(3, len(insights)))
    for i, item in enumerate(insights):
        with insight_cols[i % len(insight_cols)]:
            render = tone_renderer.get(item["tone"], st.info)
            render(f"{item['icon']} **{item['title']}**\n\n{item['body']}")
else:
    st.caption("Not enough data yet for insights.")

st.divider()

# --- Top category + savings sparkline + quick nav ---
col_a, col_b = st.columns([1, 2])

with col_a:
    st.subheader("Top Spending Category")
    cat = kpis.get("largest_expense_category", "N/A")
    st.markdown(f"### 🏆 {cat}")

    summary_df = monthly_summary(df)
    if not summary_df.empty and len(summary_df) > 1:
        spark = go.Figure()
        spark.add_trace(
            go.Scatter(
                x=summary_df["Month"],
                y=summary_df["Savings"],
                mode="lines+markers",
                line=dict(color="#3498db", width=2),
                marker=dict(size=5),
                hovertemplate="%{x}<br>Savings: " + currency + "%{y:,.0f}<extra></extra>",
            )
        )
        spark.add_hline(y=0, line_dash="dot", line_color="gray")
        spark.update_layout(
            title="Net savings trend",
            height=180,
            margin=dict(l=0, r=0, t=30, b=0),
            xaxis_title=None,
            yaxis_title=None,
            showlegend=False,
        )
        st.plotly_chart(spark, use_container_width=True)

with col_b:
    st.subheader("Quick Navigation")
    nav_cols = st.columns(3)
    nav_cols[0].page_link("pages/3_Monthly_Summary.py", label="📊 Monthly Summary")
    nav_cols[1].page_link("pages/4_Category_Breakdown.py", label="🥧 Category Breakdown")
    nav_cols[2].page_link("pages/5_Daily_Spending.py", label="📅 Daily Spending")
