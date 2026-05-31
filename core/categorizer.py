"""
categorizer.py
--------------
Applies keyword-based rules to categorize financial transactions.
"""

import pandas as pd


def apply_rules(df: pd.DataFrame, rules: list[dict]) -> pd.DataFrame:
    """
    Apply keyword rules to categorize transactions.

    df: cleaned DataFrame with columns: Date, Description, Debit, Credit, Balance, Amount, Month
    rules: list of rule dicts with keys: keyword, category, match_type, priority
           (already sorted by priority ascending from rules_store.load_rules())

    Returns df with two added columns:
    - Category: str (the matched category, or "Uncategorized")
    - Category_Source: str ("rule" | "uncategorized")

    NOTE: Returns a COPY of df, does not mutate input.
    """
    result = df.copy()
    result["Category"] = None
    result["Category_Source"] = None

    desc_upper = result["Description"].str.upper().fillna("")
    unassigned = result["Category"].isna()

    for rule in rules:  # already sorted by priority ascending
        if not unassigned.any():
            break

        kw = rule["keyword"].upper()
        match_type = rule["match_type"]

        if match_type == "contains":
            mask = desc_upper.str.contains(kw, regex=False, na=False)
        elif match_type == "starts_with":
            mask = desc_upper.str.startswith(kw, na=False)
        else:  # exact
            mask = desc_upper == kw

        to_assign = mask & unassigned
        result.loc[to_assign, "Category"] = rule["category"]
        result.loc[to_assign, "Category_Source"] = "rule"
        unassigned = result["Category"].isna()

    # Fill unmatched rows
    result.loc[result["Category"].isna(), "Category"] = "Uncategorized"
    result.loc[result["Category_Source"].isna(), "Category_Source"] = "uncategorized"

    return result


def recategorize(df: pd.DataFrame, rules: list[dict]) -> pd.DataFrame:
    """
    Re-apply rules but preserve manually-set categories.

    For rows where Category_Source == "manual", keep existing Category.
    For all other rows, re-run apply_rules logic.

    Returns updated df copy.
    """
    # Identify manually overridden rows before we drop the columns
    manual_mask = df.get("Category_Source", pd.Series(dtype=str)) == "manual"

    # Re-run apply_rules on entire df (drop old Category columns first)
    result = apply_rules(
        df.drop(columns=["Category", "Category_Source"], errors="ignore"), rules
    )

    # Restore manual overrides
    if manual_mask.any():
        result.loc[manual_mask, "Category"] = df.loc[manual_mask, "Category"]
        result.loc[manual_mask, "Category_Source"] = "manual"

    return result
