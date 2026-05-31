import pandas as pd

from core.analyzer import merchant_totals


def _df():
    return pd.DataFrame(
        {
            "Date": pd.to_datetime(
                ["2026-05-01", "2026-05-02", "2026-05-03", "2026-05-04"]
            ),
            "Description": [
                "UPI/SWIGGY INSTAMART/111",
                "UPI/SWIGGY INSTAMART/222",
                "POS ZEPTO MARKETPLACE",
                "NEFT SALARY ACME",
            ],
            "Debit": [200.0, 300.0, 150.0, 0.0],
            "Credit": [0.0, 0.0, 0.0, 5000.0],
            "Balance": [0.0, 0.0, 0.0, 0.0],
            "Amount": [-200.0, -300.0, -150.0, 5000.0],
            "Month": ["2026-05", "2026-05", "2026-05", "2026-05"],
            "Category": ["Groceries", "Groceries", "Groceries", "Income"],
            "Category_Source": ["rule", "rule", "rule", "rule"],
        }
    )


def test_groups_and_sorts_by_total_desc():
    res = merchant_totals(_df(), category="Groceries")
    assert list(res["Merchant"]) == ["Swiggy Instamart", "Zepto Marketplace"]
    assert list(res["Total"]) == [500.0, 150.0]
    assert list(res["Count"]) == [2, 1]


def test_unknown_category_is_empty():
    res = merchant_totals(_df(), category="Travel")
    assert res.empty


def test_month_filter():
    res = merchant_totals(_df(), category="Groceries", month="2026-04")
    assert res.empty
