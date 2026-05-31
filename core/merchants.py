"""
core/merchants.py — best-effort merchant-name extraction from bank narrations.

Pure (no Streamlit). Used to break a category's spend down by merchant.
"""

from __future__ import annotations

import re

# Payment-rail / noise tokens that are never the merchant name.
_NOISE = {
    "UPI", "POS", "NEFT", "IMPS", "RTGS", "ACH", "ATM", "NACH", "ECS",
    "MMT", "PCD", "VPS", "TXN", "REF", "PAYMENT", "PAYTM", "TO", "FROM",
    "MERCHANT", "PURCHASE", "CARD", "DEBIT", "CREDIT", "BIL",
    "BILLPAY", "TRANSFER", "PAID", "VIA",
}

_SPLIT_RE = re.compile(r"[\/\-\|:;,*#]+|\s{2,}")
_HAS_DIGIT_RE = re.compile(r"\d")


def _is_noise(tok: str) -> bool:
    if tok in _NOISE:
        return True
    if _HAS_DIGIT_RE.search(tok):  # ref ids, account numbers, dates, amounts
        return True
    if len(tok) <= 1:
        return True
    return False


def extract_merchant(description: str) -> str:
    """
    Parse a clean, human-readable merchant name out of a transaction narration.

    Strips payment-rail keywords (UPI/POS/NEFT/...), reference numbers, and
    date/amount-like tokens, then returns the first 1-2 surviving alphabetic
    tokens Title-Cased. Returns "Unknown" if nothing meaningful remains.
    """
    if description is None:
        return "Unknown"

    text = str(description).strip().upper()
    if not text:
        return "Unknown"

    # Split on rail delimiters AND whitespace into individual tokens.
    parts: list[str] = []
    for chunk in _SPLIT_RE.split(text):
        parts.extend(chunk.split())

    meaningful = [tok for tok in parts if not _is_noise(tok)]
    if not meaningful:
        return "Unknown"

    merchant = " ".join(meaningful[:2])
    return merchant.title()
