"""
Regression tests guarding against payment-rail prefixes (UPI/NEFT/IMPS/RTGS)
being treated as a spending category. On Indian statements every line carries
a "UPI/..." prefix, so a broad "UPI -> Transfers" rule would sweep real
merchant spend into the excluded Transfers bucket and break reconciliation.
"""

import pandas as pd

from core.categorizer import apply_rules
from utils.rules_store import load_rules
from core.analyzer import category_totals, kpi_metrics


def _frame(descs, debits):
    n = len(descs)
    return pd.DataFrame(
        {
            "Date": pd.to_datetime(["2026-05-01"] * n),
            "Description": descs,
            "Debit": debits,
            "Credit": [0.0] * n,
            "Balance": [0.0] * n,
            "Amount": [-d for d in debits],
            "Month": ["2026-05"] * n,
        }
    )


def test_upi_merchant_not_swept_into_transfers():
    # A UPI merchant payment must not be force-tagged Transfers just because
    # the narration contains the "UPI" rail prefix.
    df = _frame(["UPI/P2M/627991314587/Blinkit/UPIInt/HDFC BANK LTD"], [461.0])
    res = apply_rules(df, load_rules())
    assert res.iloc[0]["Category"] != "Transfers"


def test_expense_breakdown_reconciles_with_total():
    # With no genuine self-transfers, the category breakdown must sum to the
    # total-expenses KPI — nothing silently hidden.
    df = _frame(
        ["UPI/P2M/1/Blinkit/x", "UPI/P2M/2/Some Random Person/x"],
        [461.0, 1000.0],
    )
    res = apply_rules(df, load_rules())
    exp_df, _ = category_totals(res)
    k = kpi_metrics(res)
    assert round(exp_df["Total"].sum(), 2) == round(k["total_expenses"], 2)
