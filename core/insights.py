"""
core/insights.py — Auto-generated, human-readable insights for the
Personal Financial Analysis app.

All functions are PURE (no Streamlit). They take the categorized_df (or a
summary frame) and return plain dicts / lists that the pages render.

categorized_df schema:
    Date, Description, Debit, Credit, Balance, Amount, Month,
    Category, Category_Source
"""

from __future__ import annotations

import pandas as pd

from core.analyzer import (
    category_totals,
    daily_totals,
    monthly_summary,
)


def _fmt(value: float, currency: str = "₹") -> str:
    """Format a money amount like ₹1,234."""
    return f"{currency}{value:,.0f}"


def savings_health(kpis: dict) -> dict:
    """
    Classify the overall savings rate into a health band.

    Returns
    -------
    dict with keys: label, tone ('good'|'warn'|'bad'), emoji, rate, progress
        progress is a 0.0–1.0 float suitable for st.progress.
    """
    rate = float(kpis.get("savings_rate_pct", 0.0))

    if rate >= 20:
        label, tone, emoji = "Healthy", "good", "💚"
    elif rate >= 0:
        label, tone, emoji = "Watch", "warn", "💛"
    else:
        label, tone, emoji = "Overspending", "bad", "🔴"

    progress = max(0.0, min(rate / 100.0, 1.0))
    return {
        "label": label,
        "tone": tone,
        "emoji": emoji,
        "rate": rate,
        "progress": progress,
    }


def month_over_month(summary_df: pd.DataFrame) -> dict:
    """
    Compare the latest month's expenses to the previous month's.

    Parameters
    ----------
    summary_df : output of analyzer.monthly_summary (Month, Income, Expenses, ...)

    Returns
    -------
    dict with keys: available, latest_month, prev_month, pct_change, direction
        direction is 'up' | 'down' | 'flat'. When fewer than 2 months exist,
        available is False and the other keys are None/0.
    """
    if summary_df is None or len(summary_df) < 2:
        return {
            "available": False,
            "latest_month": None,
            "prev_month": None,
            "pct_change": 0.0,
            "direction": "flat",
        }

    ordered = summary_df.sort_values("Month").reset_index(drop=True)
    latest = ordered.iloc[-1]
    prev = ordered.iloc[-2]

    prev_exp = float(prev["Expenses"])
    latest_exp = float(latest["Expenses"])

    if prev_exp == 0:
        pct_change = 0.0
    else:
        pct_change = (latest_exp - prev_exp) / prev_exp * 100.0

    if pct_change > 0.05:
        direction = "up"
    elif pct_change < -0.05:
        direction = "down"
    else:
        direction = "flat"

    return {
        "available": True,
        "latest_month": str(latest["Month"]),
        "prev_month": str(prev["Month"]),
        "pct_change": pct_change,
        "direction": direction,
    }


def headline_insights(df: pd.DataFrame, currency: str = "₹") -> list[dict]:
    """
    Produce a list of human-readable insight callouts.

    Returns
    -------
    list[dict], each with keys: icon, title, body, tone
        tone is one of 'good' | 'warn' | 'bad' | 'info'.
        Returns [] when df is empty.
    """
    if df is None or df.empty:
        return []

    out: list[dict] = []

    # --- Top expense category + share ---
    expense_df, _ = category_totals(df)
    if not expense_df.empty:
        top = expense_df.iloc[0]
        out.append(
            {
                "icon": "🏆",
                "title": "Top Expense Category",
                "body": f"**{top['Category']}** is your biggest spend at "
                f"{_fmt(top['Total'], currency)} "
                f"({top['Pct_of_Total']:.0f}% of expenses).",
                "tone": "info",
            }
        )

    # --- Best & worst savings month ---
    summary = monthly_summary(df)
    if not summary.empty:
        best = summary.loc[summary["Savings"].idxmax()]
        out.append(
            {
                "icon": "🌟",
                "title": "Best Saving Month",
                "body": f"**{best['Month']}** — you saved "
                f"{_fmt(best['Savings'], currency)} "
                f"({best['Savings_Rate']:.0f}% rate).",
                "tone": "good",
            }
        )
        if len(summary) > 1:
            worst = summary.loc[summary["Savings"].idxmin()]
            worst_tone = "bad" if worst["Savings"] < 0 else "warn"
            out.append(
                {
                    "icon": "⚠️",
                    "title": "Tightest Month",
                    "body": f"**{worst['Month']}** had the lowest savings at "
                    f"{_fmt(worst['Savings'], currency)} "
                    f"({worst['Savings_Rate']:.0f}% rate).",
                    "tone": worst_tone,
                }
            )

    # --- Average daily spend & busiest day ---
    daily = daily_totals(df)
    if not daily.empty:
        avg_daily = float(daily["Total_Debit"].mean())
        out.append(
            {
                "icon": "📅",
                "title": "Average Daily Spend",
                "body": f"You spend about {_fmt(avg_daily, currency)} per active day.",
                "tone": "info",
            }
        )
        busiest = daily.loc[daily["Total_Debit"].idxmax()]
        out.append(
            {
                "icon": "🔥",
                "title": "Busiest Spending Day",
                "body": f"**{busiest['Date']}** — {_fmt(busiest['Total_Debit'], currency)} "
                f"spent across {int(busiest['Transaction_Count'])} transactions.",
                "tone": "warn",
            }
        )

    # --- Largest single transaction ---
    debits = df[df["Debit"] > 0]
    if not debits.empty:
        biggest = debits.loc[debits["Debit"].idxmax()]
        desc = str(biggest["Description"])
        if len(desc) > 40:
            desc = desc[:37] + "..."
        out.append(
            {
                "icon": "💳",
                "title": "Biggest Transaction",
                "body": f"{_fmt(biggest['Debit'], currency)} — {desc} "
                f"({biggest['Category']}).",
                "tone": "info",
            }
        )

    return out
