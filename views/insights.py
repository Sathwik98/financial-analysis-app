"""Insights & Categories view — KPIs, insights, monthly trend, category breakdown."""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from core.analyzer import kpi_metrics, monthly_summary, category_totals, merchant_totals
from core.insights import savings_health, headline_insights
from views._charts import style_dark


def _kpis_and_insights(df, currency):
    kpis = kpi_metrics(df)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Income", f"{currency}{kpis['total_income']:,.2f}")
    c2.metric("Total Expenses", f"{currency}{kpis['total_expenses']:,.2f}")
    c3.metric("Net Savings", f"{currency}{kpis['net_savings']:,.2f}",
              delta=f"{kpis['savings_rate_pct']:.1f}% savings rate",
              delta_color="normal" if kpis["net_savings"] >= 0 else "inverse")
    c4.metric("Transactions", f"{kpis['transaction_count']:,}",
              delta=f"{kpis['months_covered']} month(s)", delta_color="off")

    health = savings_health(kpis)
    st.markdown(f"#### {health['emoji']} Savings health: **{health['label']}** "
                f"({health['rate']:.1f}% rate)")
    st.progress(health["progress"])

    st.subheader("✨ Insights")
    insights = headline_insights(df, currency=currency)
    if insights:
        renderer = {"good": st.success, "warn": st.warning, "bad": st.error, "info": st.info}
        cols = st.columns(min(3, len(insights)))
        for i, item in enumerate(insights):
            with cols[i % len(cols)]:
                renderer.get(item["tone"], st.info)(
                    f"{item['icon']} **{item['title']}**\n\n{item['body']}")
    else:
        st.caption("Not enough data yet for insights.")


def _monthly_trend(df, currency):
    summary = monthly_summary(df)
    if summary.empty:
        return
    st.subheader("📊 Monthly Trend")
    fig = go.Figure()
    fig.add_trace(go.Bar(x=summary["Month"], y=summary["Income"], name="Income",
                         marker_color="#2ecc71"))
    fig.add_trace(go.Bar(x=summary["Month"], y=summary["Expenses"], name="Expenses",
                         marker_color="#e74c3c"))
    fig.add_trace(go.Scatter(x=summary["Month"], y=summary["Savings"], name="Savings",
                             mode="lines+markers", line=dict(color="#3498db", width=2)))
    style_dark(fig, barmode="group", height=320, margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(summary, use_container_width=True, hide_index=True)


def _category_breakdown(df, currency):
    st.subheader("🥧 Category Breakdown")
    months = ["All months"] + sorted(df["Month"].unique().tolist())
    selected = st.selectbox("Month", months, key="insights_cat_month")
    month_filter = None if selected == "All months" else selected

    expense_df, income_df = category_totals(df, month=month_filter)
    if expense_df.empty:
        st.info("No expense data for the selected period.")
        return

    medals = ["🥇", "🥈", "🥉"]
    top3 = expense_df.head(3).reset_index(drop=True)
    hl = st.columns(len(top3))
    for i, row in top3.iterrows():
        hl[i].metric(f"{medals[i]} {row['Category']}", f"{currency}{row['Total']:,.0f}",
                     delta=f"{row['Pct_of_Total']:.0f}% of spend", delta_color="off")

    left, right = st.columns([1, 1])
    with left:
        fig = px.pie(expense_df, values="Total", names="Category",
                     title="Expense Distribution", hole=0.35)
        fig.update_traces(textposition="inside", textinfo="percent+label",
                          hovertemplate="<b>%{label}</b><br>" + currency +
                          "%{value:,.2f}<br>%{percent}<extra></extra>")
        style_dark(fig, height=400)
        st.plotly_chart(fig, use_container_width=True)
    with right:
        max_pct = float(expense_df["Pct_of_Total"].max()) or 100.0
        st.dataframe(expense_df, use_container_width=True, hide_index=True,
                     column_config={
                         "Total": st.column_config.NumberColumn("Total", format=f"{currency}%.0f"),
                         "Count": st.column_config.NumberColumn("Txns"),
                         "Pct_of_Total": st.column_config.ProgressColumn(
                             "% of Total", format="%.1f%%", min_value=0.0, max_value=max_pct),
                     })

    # Reconciliation: the breakdown excludes Income/Transfers, so make the
    # gap between categorised spend and total debits explicit (never hide it).
    month_df = df if month_filter is None else df[df["Month"] == month_filter]
    total_debit = float(month_df.loc[month_df["Amount"] < 0, "Amount"].abs().sum())
    categorised = float(expense_df["Total"].sum())
    excluded = total_debit - categorised
    recon = (f"Categorised **{currency}{categorised:,.0f}** of "
             f"**{currency}{total_debit:,.0f}** total debits")
    if excluded > 0.5:
        recon += (f" — **{currency}{excluded:,.0f}** in transfers/income "
                  f"is excluded from the breakdown")
    st.caption(recon)

    st.markdown("##### 🔎 Merchant breakdown by category")
    st.caption("Expand a category to see spend grouped by detected merchant.")
    for _, row in expense_df.iterrows():
        cat = row["Category"]
        with st.expander(f"{cat} — {currency}{row['Total']:,.0f}"):
            mt = merchant_totals(df, category=cat, month=month_filter)
            if mt.empty:
                st.caption("No merchant detail available.")
            else:
                disp = mt.copy()
                disp["Total"] = disp["Total"].apply(lambda x: f"{currency}{x:,.0f}")
                st.dataframe(disp, use_container_width=True, hide_index=True)

    if not income_df.empty:
        st.divider()
        st.subheader("💰 Income by Category")
        inc = income_df.copy()
        inc["Total"] = inc["Total"].apply(lambda x: f"{currency}{x:,.2f}")
        inc["Pct_of_Total"] = inc["Pct_of_Total"].apply(lambda x: f"{x:.1f}%")
        st.dataframe(inc.rename(columns={"Pct_of_Total": "% of Total"}),
                     use_container_width=True, hide_index=True)


def render(df, currency: str) -> None:
    _kpis_and_insights(df, currency)
    st.divider()
    _monthly_trend(df, currency)
    st.divider()
    _category_breakdown(df, currency)
