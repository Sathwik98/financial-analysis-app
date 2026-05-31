"""
Unit tests for core/insights.py.

Builds a small synthetic categorized_df (same schema the app uses) and asserts
each insight helper returns the expected values.
"""

import sys
from pathlib import Path

import pandas as pd
import pytest

# Make the app package importable when run from the repo root or the app dir.
APP_DIR = Path(__file__).resolve().parent.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from core import insights
from core.analyzer import kpi_metrics, monthly_summary


def _row(date, desc, debit, credit, category, source="rule", balance=0.0):
    amount = credit - debit
    return {
        "Date": pd.Timestamp(date),
        "Description": desc,
        "Debit": float(debit),
        "Credit": float(credit),
        "Balance": float(balance),
        "Amount": float(amount),
        "Month": pd.Timestamp(date).strftime("%Y-%m"),
        "Category": category,
        "Category_Source": source,
    }


@pytest.fixture
def df():
    rows = [
        # 2024-01: income 5000, expenses Food 1000 + Rent 2000 = 3000  -> savings 2000 (40%)
        _row("2024-01-01", "SALARY", 0, 5000, "Income"),
        _row("2024-01-05", "SWIGGY", 1000, 0, "Food"),
        _row("2024-01-10", "RENT", 2000, 0, "Rent"),
        # 2024-02: income 5000, expenses Food 3000 + Rent 2000 = 5000 -> savings 0 (0%)
        _row("2024-02-01", "SALARY", 0, 5000, "Income"),
        _row("2024-02-07", "BIG GROCERY", 3000, 0, "Food"),
        _row("2024-02-10", "RENT", 2000, 0, "Rent"),
    ]
    return pd.DataFrame(rows)


def test_savings_health_healthy():
    out = insights.savings_health({"savings_rate_pct": 40.0})
    assert out["label"] == "Healthy"
    assert out["tone"] == "good"
    assert 0.0 <= out["progress"] <= 1.0


def test_savings_health_watch():
    out = insights.savings_health({"savings_rate_pct": 10.0})
    assert out["label"] == "Watch"
    assert out["tone"] == "warn"


def test_savings_health_overspending():
    out = insights.savings_health({"savings_rate_pct": -15.0})
    assert out["label"] == "Overspending"
    assert out["tone"] == "bad"
    assert out["progress"] == 0.0


def test_month_over_month(df):
    summary = monthly_summary(df)
    out = insights.month_over_month(summary)
    assert out["available"] is True
    assert out["latest_month"] == "2024-02"
    assert out["prev_month"] == "2024-01"
    # expenses went 3000 -> 5000 = +66.7%, direction up
    assert out["direction"] == "up"
    assert round(out["pct_change"], 1) == 66.7


def test_month_over_month_single_month():
    rows = [_row("2024-01-01", "SALARY", 0, 5000, "Income")]
    summary = monthly_summary(pd.DataFrame(rows))
    out = insights.month_over_month(summary)
    assert out["available"] is False


def test_headline_insights_returns_callouts(df):
    out = insights.headline_insights(df)
    assert isinstance(out, list)
    assert len(out) >= 3
    for item in out:
        assert {"icon", "title", "body", "tone"} <= set(item.keys())

    titles = " ".join(i["title"] for i in out)
    # Top expense category overall: Rent 4000 vs Food 4000 -> tie; either acceptable.
    assert "Top Expense" in titles
    assert "Best Saving Month" in titles


def test_headline_insights_empty():
    empty = pd.DataFrame(
        columns=[
            "Date", "Description", "Debit", "Credit", "Balance",
            "Amount", "Month", "Category", "Category_Source",
        ]
    )
    assert insights.headline_insights(empty) == []


def test_biggest_transaction(df):
    out = insights.headline_insights(df)
    bodies = " ".join(i["body"] for i in out)
    # Largest single debit is 3000 (BIG GROCERY)
    assert "3,000" in bodies or "3000" in bodies
