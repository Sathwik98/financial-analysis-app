"""
core/cleaner.py
---------------
Cleans a raw bank-statement DataFrame into a canonical shape for the rest of
the pipeline.

Public API
----------
clean(df, column_map) -> pd.DataFrame
"""

from __future__ import annotations

import re
import warnings
from typing import Any

import pandas as pd

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

REQUIRED_KEYS: tuple[str, ...] = ("date", "description", "debit", "credit")
CANONICAL_COLS: list[str] = [
    "Date",
    "Description",
    "Debit",
    "Credit",
    "Balance",
    "Amount",
    "Month",
]

DATE_FORMATS: list[str] = [
    "%d-%m-%Y",   # 01-05-2026  ← Indian bank standard
    "%d/%m/%Y",   # 01/05/2026
    "%Y-%m-%d",   # 2026-05-01
    "%d-%b-%Y",   # 01-May-2026
    "%d %b %Y",   # 01 May 2026
    "%m/%d/%Y",   # 05/01/2026
    "%b %d %Y",   # May 01 2026
    "%d-%m-%y",   # 01-05-26
    "%d/%m/%y",   # 01/05/26
]

# Currency / thousands-separator characters to strip before float conversion
_CURRENCY_RE = re.compile(r"[£$€₹,]")


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------


def _strip_currency(series: pd.Series) -> pd.Series:
    """Remove currency symbols and thousands-separators, return string Series."""
    return series.astype(str).str.strip().str.replace(_CURRENCY_RE, "", regex=True)


def _to_float(series: pd.Series) -> pd.Series:
    """Convert a *cleaned* string series to float, coercing errors to NaN."""
    return pd.to_numeric(series, errors="coerce")


def _clean_amount_col(series: pd.Series) -> pd.Series:
    """Strip currency, cast to float, fill NaN → 0.0, take abs."""
    cleaned = _to_float(_strip_currency(series))
    cleaned = cleaned.fillna(0.0)
    return cleaned.abs()


def _parse_date_series(series: pd.Series) -> tuple[pd.Series, list[str]]:
    """
    Try to parse a date Series using multiple formats row-by-row.

    Returns
    -------
    parsed : pd.Series
        dtype datetime64[ns]; rows that failed all formats become NaT.
    warnings_list : list[str]
        Human-readable warning for each row that could not be parsed.
    """
    raw_strings = series.astype(str).str.strip()
    parsed = pd.Series([pd.NaT] * len(series), dtype="datetime64[ns]", index=series.index)
    warnings_list: list[str] = []

    for idx, raw in raw_strings.items():
        if raw in ("", "nan", "NaT", "NaN"):
            warnings_list.append(f"Row {idx}: empty date value — row will be dropped.")
            continue

        success = False
        for fmt in DATE_FORMATS:
            try:
                parsed.at[idx] = pd.to_datetime(raw, format=fmt)
                success = True
                break
            except (ValueError, TypeError):
                continue

        if not success:
            warnings_list.append(
                f"Row {idx}: could not parse date '{raw}' with any known format — row will be dropped."
            )

    return parsed, warnings_list


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def clean(df: pd.DataFrame, column_map: dict[str, str]) -> pd.DataFrame:
    """
    Clean raw bank statement DataFrame.

    Parameters
    ----------
    df : pd.DataFrame
        Raw DataFrame as read from the uploaded file.
    column_map : dict
        Maps canonical key names to actual column names present in *df*.
        Required keys: "date", "description", "debit", "credit".
        Optional key: "balance".

    Returns
    -------
    pd.DataFrame
        Cleaned DataFrame with canonical columns:
        Date, Description, Debit, Credit, Balance, Amount, Month.

    Raises
    ------
    ValueError
        If required keys are absent from *column_map* or if no rows survive
        cleaning.
    """
    # ------------------------------------------------------------------ #
    # 0. Validate column_map
    # ------------------------------------------------------------------ #
    missing_keys = [k for k in REQUIRED_KEYS if k not in column_map]
    if missing_keys:
        raise ValueError(
            f"column_map is missing required keys: {missing_keys}. "
            f"Provide mappings for: {list(REQUIRED_KEYS)}."
        )

    # Work on a copy so we never mutate the caller's data
    df = df.copy()

    # ------------------------------------------------------------------ #
    # 1. Rename columns to canonical names
    # ------------------------------------------------------------------ #
    rename_map: dict[str, str] = {
        column_map["date"]: "Date",
        column_map["description"]: "Description",
        column_map["debit"]: "Debit",
        column_map["credit"]: "Credit",
    }
    has_balance = "balance" in column_map
    if has_balance:
        rename_map[column_map["balance"]] = "Balance"

    df = df.rename(columns=rename_map)

    # ------------------------------------------------------------------ #
    # 2. Drop rows where ALL of Date, Description, Debit, Credit are null
    # ------------------------------------------------------------------ #
    def _is_null_or_empty(val: Any) -> bool:
        if pd.isna(val):
            return True
        return str(val).strip() == ""

    key_cols = ["Date", "Description", "Debit", "Credit"]
    all_null_mask = df[key_cols].apply(lambda col: col.map(_is_null_or_empty)).all(axis=1)
    df = df[~all_null_mask].reset_index(drop=True)

    # ------------------------------------------------------------------ #
    # 3. Parse dates
    # ------------------------------------------------------------------ #
    parsed_dates, date_warnings = _parse_date_series(df["Date"])
    df["Date"] = parsed_dates

    for w in date_warnings:
        warnings.warn(w, UserWarning, stacklevel=2)

    # Drop rows where date could not be parsed (NaT)
    df = df[df["Date"].notna()].reset_index(drop=True)

    # ------------------------------------------------------------------ #
    # 4. Clean amount columns (Debit, Credit)
    # ------------------------------------------------------------------ #
    df["Debit"] = _clean_amount_col(df["Debit"])
    df["Credit"] = _clean_amount_col(df["Credit"])

    # ------------------------------------------------------------------ #
    # 5. Clean Balance column
    # ------------------------------------------------------------------ #
    if has_balance and "Balance" in df.columns:
        df["Balance"] = _clean_amount_col(df["Balance"])
    else:
        df["Balance"] = 0.0

    # ------------------------------------------------------------------ #
    # 6. Clean Description
    # ------------------------------------------------------------------ #
    df["Description"] = df["Description"].astype(str).str.strip()
    df["Description"] = df["Description"].replace({"": "Unknown", "nan": "Unknown", "NaN": "Unknown"})
    df["Description"] = df["Description"].fillna("Unknown")

    # ------------------------------------------------------------------ #
    # 7. Derive Amount (signed: positive = income, negative = expense)
    # ------------------------------------------------------------------ #
    df["Amount"] = df["Credit"] - df["Debit"]

    # ------------------------------------------------------------------ #
    # 8. Derive Month as "YYYY-MM"
    # ------------------------------------------------------------------ #
    df["Month"] = df["Date"].dt.strftime("%Y-%m")

    # ------------------------------------------------------------------ #
    # 9. Sort by Date ascending, reset index
    # ------------------------------------------------------------------ #
    df = df.sort_values("Date", ascending=True).reset_index(drop=True)

    # ------------------------------------------------------------------ #
    # 10. Validate non-empty result
    # ------------------------------------------------------------------ #
    if len(df) == 0:
        raise ValueError(
            "No rows remain after cleaning. Check that the file contains valid "
            "date values and that column_map points to the correct columns."
        )

    # ------------------------------------------------------------------ #
    # 11. Return with canonical column order
    # ------------------------------------------------------------------ #
    return df[CANONICAL_COLS]
