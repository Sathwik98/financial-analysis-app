"""
analyzer.py — Aggregation and KPI computation for the Personal Financial Analysis app.

Input: categorized_df with columns:
    Date, Description, Debit, Credit, Balance, Amount, Month, Category, Category_Source
"""

from __future__ import annotations

import pandas as pd

from core.merchants import extract_merchant


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _filter_month(df: pd.DataFrame, month: str | None) -> pd.DataFrame:
    """Return rows matching the given 'YYYY-MM' month string, or all rows if None."""
    if month is None:
        return df
    return df[df["Month"] == month]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def monthly_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    Group by Month and compute Income, Expenses, Savings, Savings_Rate,
    and Transaction_Count.

    Returns
    -------
    pd.DataFrame
        Columns: Month, Income, Expenses, Savings, Savings_Rate, Transaction_Count
        Sorted by Month ascending.
    """
    if df.empty:
        return pd.DataFrame(
            columns=["Month", "Income", "Expenses", "Savings", "Savings_Rate", "Transaction_Count"]
        )

    def _agg(grp: pd.DataFrame) -> pd.Series:
        income = grp.loc[grp["Amount"] > 0, "Amount"].sum()
        expenses = grp.loc[grp["Amount"] < 0, "Amount"].abs().sum()
        savings = income - expenses
        savings_rate = round(savings / income * 100, 1) if income != 0 else 0.0
        return pd.Series(
            {
                "Income": income,
                "Expenses": expenses,
                "Savings": savings,
                "Savings_Rate": savings_rate,
                "Transaction_Count": len(grp),
            }
        )

    result = df.groupby("Month", sort=True).apply(_agg).reset_index()
    result["Transaction_Count"] = result["Transaction_Count"].astype(int)
    return result[["Month", "Income", "Expenses", "Savings", "Savings_Rate", "Transaction_Count"]]


def category_totals(
    df: pd.DataFrame, month: str | None = None
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Compute per-category totals for expenses and income.

    Parameters
    ----------
    df : pd.DataFrame
        categorized_df
    month : str, optional
        'YYYY-MM' string to restrict analysis to a single month.

    Returns
    -------
    (expense_df, income_df)
        expense_df columns: Category, Total, Count, Pct_of_Total  (sorted by Total desc)
        income_df  columns: Category, Total, Count, Pct_of_Total  (sorted by Total desc)
    """
    EXCLUDE_FROM_EXPENSES = {"Income", "Transfers"}

    filtered = _filter_month(df, month)

    # --- Expenses ---
    exp_rows = filtered[
        (filtered["Amount"] < 0)
        & (~filtered["Category"].isin(EXCLUDE_FROM_EXPENSES))
    ]

    if exp_rows.empty:
        expense_df = pd.DataFrame(columns=["Category", "Total", "Count", "Pct_of_Total"])
    else:
        exp_grp = (
            exp_rows.groupby("Category")
            .agg(Total=("Amount", lambda s: s.abs().sum()), Count=("Amount", "count"))
            .reset_index()
        )
        total_exp = exp_grp["Total"].sum()
        exp_grp["Pct_of_Total"] = (
            (exp_grp["Total"] / total_exp * 100).round(1) if total_exp != 0 else 0.0
        )
        expense_df = exp_grp.sort_values("Total", ascending=False).reset_index(drop=True)

    # --- Income ---
    inc_rows = filtered[filtered["Amount"] > 0]

    if inc_rows.empty:
        income_df = pd.DataFrame(columns=["Category", "Total", "Count", "Pct_of_Total"])
    else:
        inc_grp = (
            inc_rows.groupby("Category")
            .agg(Total=("Amount", "sum"), Count=("Amount", "count"))
            .reset_index()
        )
        total_inc = inc_grp["Total"].sum()
        inc_grp["Pct_of_Total"] = (
            (inc_grp["Total"] / total_inc * 100).round(1) if total_inc != 0 else 0.0
        )
        income_df = inc_grp.sort_values("Total", ascending=False).reset_index(drop=True)

    return expense_df, income_df


def daily_totals(df: pd.DataFrame, month: str | None = None) -> pd.DataFrame:
    """
    Group transactions by calendar date.

    Parameters
    ----------
    df : pd.DataFrame
        categorized_df
    month : str, optional
        'YYYY-MM' to restrict to a single month.

    Returns
    -------
    pd.DataFrame
        Columns: Date, Total_Debit, Total_Credit, Transaction_Count, Top_Category
        Sorted by Date ascending.
    """
    filtered = _filter_month(df, month)

    if filtered.empty:
        return pd.DataFrame(
            columns=["Date", "Total_Debit", "Total_Credit", "Transaction_Count", "Top_Category"]
        )

    # Work on a copy so we don't mutate the caller's data
    work = filtered.copy()
    work["_date"] = work["Date"].dt.date

    def _top_category(grp: pd.DataFrame) -> str:
        """Return the category with the highest total Debit for the day."""
        debit_grp = grp[grp["Debit"] > 0]
        if debit_grp.empty:
            return "—"  # em-dash "—"
        return debit_grp.groupby("Category")["Debit"].sum().idxmax()

    agg = (
        work.groupby("_date")
        .apply(
            lambda g: pd.Series(
                {
                    "Total_Debit": g["Debit"].sum(),
                    "Total_Credit": g["Credit"].sum(),
                    "Transaction_Count": len(g),
                    "Top_Category": _top_category(g),
                }
            )
        )
        .reset_index()
        .rename(columns={"_date": "Date"})
    )

    agg["Transaction_Count"] = agg["Transaction_Count"].astype(int)
    agg = agg.sort_values("Date").reset_index(drop=True)
    return agg[["Date", "Total_Debit", "Total_Credit", "Transaction_Count", "Top_Category"]]


def kpi_metrics(df: pd.DataFrame) -> dict:
    """
    Compute high-level KPIs across the entire dataset.

    Returns
    -------
    dict with keys:
        total_income, total_expenses, net_savings, savings_rate_pct,
        largest_expense_category, transaction_count, months_covered
    """
    EXCLUDE_FROM_EXPENSES = {"Income", "Transfers"}

    if df.empty:
        return {
            "total_income": 0.0,
            "total_expenses": 0.0,
            "net_savings": 0.0,
            "savings_rate_pct": 0.0,
            "largest_expense_category": "",
            "transaction_count": 0,
            "months_covered": 0,
        }

    total_income = float(df.loc[df["Amount"] > 0, "Amount"].sum())
    total_expenses = float(df.loc[df["Amount"] < 0, "Amount"].abs().sum())
    net_savings = total_income - total_expenses
    savings_rate_pct = (
        round(net_savings / total_income * 100, 1) if total_income != 0 else 0.0
    )

    # Largest expense category (excluding transfers/income)
    exp_rows = df[
        (df["Amount"] < 0) & (~df["Category"].isin(EXCLUDE_FROM_EXPENSES))
    ]
    if exp_rows.empty:
        largest_expense_category = ""
    else:
        largest_expense_category = (
            exp_rows.groupby("Category")["Amount"]
            .apply(lambda s: s.abs().sum())
            .idxmax()
        )

    return {
        "total_income": total_income,
        "total_expenses": total_expenses,
        "net_savings": net_savings,
        "savings_rate_pct": savings_rate_pct,
        "largest_expense_category": str(largest_expense_category),
        "transaction_count": int(len(df)),
        "months_covered": int(df["Month"].nunique()),
    }


def merchant_totals(
    df: pd.DataFrame, category: str, month: str | None = None
) -> pd.DataFrame:
    """
    Break a single expense category down by detected merchant.

    Returns columns: Merchant, Total, Count — sorted by Total desc.
    Restricted to expense rows (Amount < 0) of the given category.
    """
    filtered = _filter_month(df, month)
    rows = filtered[(filtered["Amount"] < 0) & (filtered["Category"] == category)]

    if rows.empty:
        return pd.DataFrame(columns=["Merchant", "Total", "Count"])

    work = rows.copy()
    work["Merchant"] = work["Description"].apply(extract_merchant)
    grp = (
        work.groupby("Merchant")
        .agg(Total=("Amount", lambda s: float(s.abs().sum())), Count=("Amount", "count"))
        .reset_index()
    )
    grp["Count"] = grp["Count"].astype(int)
    return grp.sort_values("Total", ascending=False).reset_index(drop=True)
