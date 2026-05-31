"""
utils/rules_store.py
Manages loading and saving keyword categorization rules for the
Personal Financial Analysis app.
"""

import json
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"
DEFAULT_RULES_PATH = DATA_DIR / "default_rules.json"
USER_RULES_PATH = DATA_DIR / "user_rules.json"

_ALL_CATEGORIES = [
    "Bank Charges",
    "Bills & Utilities",
    "Cash Withdrawal",
    "Education",
    "Entertainment",
    "Food & Dining",
    "Groceries",
    "Income",
    "Medical / Health",
    "Miscellaneous",
    "Refunds",
    "Rent / EMI",
    "Shopping",
    "Subscriptions",
    "Transfers",
    "Transport",
    "Travel",
]


def load_rules() -> list[dict]:
    """
    Load and merge default rules and user rules.

    - Load default_rules.json (never modified)
    - Load user_rules.json (created as [] if missing)
    - Merge: user rules override defaults by keyword (case-insensitive)
    - Sort result by priority ascending
    - Return merged list
    """
    # Load default rules
    with open(DEFAULT_RULES_PATH, "r", encoding="utf-8") as f:
        default_rules: list[dict] = json.load(f)

    # Load (or initialise) user rules
    if not USER_RULES_PATH.exists():
        USER_RULES_PATH.write_text("[]", encoding="utf-8")
    with open(USER_RULES_PATH, "r", encoding="utf-8") as f:
        user_rules: list[dict] = json.load(f)

    # Build lookup: keyword (lower) -> rule, starting from defaults
    merged: dict[str, dict] = {
        rule["keyword"].lower(): rule for rule in default_rules
    }

    # User rules override by keyword (case-insensitive)
    for rule in user_rules:
        merged[rule["keyword"].lower()] = rule

    # Sort by priority ascending (rules without "priority" sort last)
    result = sorted(merged.values(), key=lambda r: r.get("priority", float("inf")))
    return result


def save_user_rules(rules: list[dict]) -> None:
    """
    Save the user rules to user_rules.json.
    Saves whatever list is passed in directly to user_rules.json.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(USER_RULES_PATH, "w", encoding="utf-8") as f:
        json.dump(rules, f, indent=2, ensure_ascii=False)


def get_all_categories() -> list[str]:
    """Return the hardcoded list of all valid categories (17 total), sorted."""
    return sorted(_ALL_CATEGORIES)
