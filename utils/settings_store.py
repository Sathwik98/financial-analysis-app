"""
utils/settings_store.py
Manages app settings (thresholds, currency) for the
Personal Financial Analysis app.
"""

import json
from pathlib import Path

SETTINGS_PATH = Path(__file__).parent.parent / "data" / "settings.json"

DEFAULT_SETTINGS: dict = {
    "daily_threshold": 2000.0,
    "currency_symbol": "₹",
    "transaction_threshold": 5000.0,
    "near_limit_pct": 80,
}


def load_settings() -> dict:
    """Load settings from settings.json; return DEFAULT_SETTINGS if file missing or corrupt."""
    try:
        with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return dict(DEFAULT_SETTINGS)


def save_settings(settings: dict) -> None:
    """Save settings dict to settings.json."""
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=4, ensure_ascii=False)


def get_setting(key: str, default=None):
    """Load settings and return value for key, or default if key missing."""
    settings = load_settings()
    return settings.get(key, default)
