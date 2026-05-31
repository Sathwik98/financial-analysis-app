import streamlit as st
import plotly.express as px
from utils.state import init_session_state
from utils.settings_store import load_settings
from core.analyzer import category_totals

init_session_state()

# Page guard
if "categorized_df" not in st.session_state or st.session_state["categorized_df"] is None:
    st.warning("Please upload and process a bank statement first.")
    st.page_link("pages/1_Upload.py", label="Go to Upload")
    st.stop()

st.title("🥧 Category Breakdown")

df = st.session_state["categorized_df"]
settings = load_settings()
currency = settings.get("currency_symbol", "₹")

# Month filter
months = ["All months"] + sorted(df["Month"].unique().tolist())
selected_month = st.selectbox("Select Month", months, key="cat_breakdown_month")
month_filter = None if selected_month == "All months" else selected_month

expense_df, income_df = category_totals(df, month=month_filter)

# ---- EXPENSES ----
st.subheader("💸 Expenses by Category")

if expense_df.empty:
    st.info("No expense data for the selected period.")
else:
    # Top-3 highlight cards
    medals = ["🥇", "🥈", "🥉"]
    top3 = expense_df.head(3).reset_index(drop=True)
    hl_cols = st.columns(len(top3))
    for i, row in top3.iterrows():
        hl_cols[i].metric(
            label=f"{medals[i]} {row['Category']}",
            value=f"{currency}{row['Total']:,.0f}",
            delta=f"{row['Pct_of_Total']:.0f}% of spend",
            delta_color="off",
        )

    left, right = st.columns([1, 1])

    with left:
        fig = px.pie(
            expense_df,
            values="Total",
            names="Category",
            title="Expense Distribution",
            hole=0.3,
        )
        fig.update_traces(
            textposition="inside",
            textinfo="percent+label",
            hovertemplate="<b>%{label}</b><br>Amount: " + currency + "%{value:,.2f}<br>%{percent}<extra></extra>",
        )
        fig.update_layout(height=400, showlegend=True)
        st.plotly_chart(fig, use_container_width=True)

    with right:
        # Top categories table with a progress-bar column for share of spend
        max_pct = float(expense_df["Pct_of_Total"].max()) or 100.0
        st.dataframe(
            expense_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Category": st.column_config.TextColumn("Category"),
                "Total": st.column_config.NumberColumn(
                    "Total", format=f"{currency}%.0f"
                ),
                "Count": st.column_config.NumberColumn("Txns"),
                "Pct_of_Total": st.column_config.ProgressColumn(
                    "% of Total",
                    format="%.1f%%",
                    min_value=0.0,
                    max_value=max_pct,
                ),
            },
        )

        total_expense = expense_df["Total"].sum()
        top_cat = expense_df.iloc[0]["Category"] if not expense_df.empty else "N/A"
        st.caption(f"Total expenses: {currency}{total_expense:,.2f} | Top category: **{top_cat}**")

# ---- INCOME ----
st.divider()
st.subheader("💰 Income by Category")

if income_df.empty:
    st.info("No income data for the selected period.")
else:
    inc_display = income_df.copy()
    inc_display["Total"] = inc_display["Total"].apply(lambda x: f"{currency}{x:,.2f}")
    inc_display["Pct_of_Total"] = inc_display["Pct_of_Total"].apply(lambda x: f"{x:.1f}%")
    inc_display = inc_display.rename(columns={"Pct_of_Total": "% of Total"})
    st.dataframe(inc_display, use_container_width=True, hide_index=True)
