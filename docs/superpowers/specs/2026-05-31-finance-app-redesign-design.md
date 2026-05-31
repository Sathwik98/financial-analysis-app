# Personal Finance Analyser — Redesign Design

**Date:** 2026-05-31
**Status:** Approved (pending spec review)

## Goal

Restructure the existing Streamlit Personal Finance Analyser from an 8-page
sidebar app into a streamlined, dark-mode, tabbed flow with a Netflix-style
top menu for settings/rules, and add a new per-merchant breakdown inside each
spending category.

## Current state (baseline)

- Streamlit multi-page app using `st.navigation` (sidebar pages).
- Pages: Dashboard, Upload, Categorize, Monthly Summary, Category Breakdown,
  Daily Spending, Rules Manager, Export.
- Pipeline: `core/cleaner.clean` → `core/categorizer.apply_rules` →
  `categorized_df` (columns: Date, Description, Debit, Credit, Balance, Amount,
  Month, Category, Category_Source).
- Rules: keyword rules in `data/default_rules.json` + `data/user_rules.json`,
  merged by `utils/rules_store.load_rules`.
- Settings: `data/settings.json` via `utils/settings_store`.
- Gating today: before processing, only Upload is reachable; after processing,
  all pages appear.

## Target design

### 1. App shell (Netflix-style)

- A **top header bar**: app title on the left; on the right a **⚙️ gear**
  control (`st.popover`) labelled "Settings & Rules".
- The popover contains two internal sub-tabs (`st.tabs`):
  - **Settings** — currency symbol, daily spending limit, near-limit %.
    Persists via `settings_store.save_settings`.
  - **Rules** — full rules CRUD (the former Rules Manager): view merged rules,
    add/edit/delete user rules via a data editor, persist via
    `rules_store.save_user_rules`. Saving rules re-runs categorization
    (`categorizer.recategorize`) on the in-session `categorized_df` so the
    change is reflected immediately.
- Below the header: **four horizontal tabs that unlock**.
  - Before a file is processed (`has_data()` is False): render ONLY the Upload
    tab. (This avoids running locked-tab code, since `st.tabs` eagerly renders
    all tab bodies.)
  - After processing: render all four tabs; default focus is Insights.

### 2. The four tabs

1. **📂 Upload** — accepts `.csv`, `.xlsx`, `.xls`. Column auto-mapping,
   raw-data preview, and Process button (ports existing `pages/1_Upload.py`
   logic). On successful processing, stores `categorized_df` and triggers a
   rerun so the remaining tabs appear.
2. **✨ Insights & Categories** — folds Dashboard + Monthly Summary + Category
   Breakdown:
   - KPI cards (income, expenses, net savings, txn count) + savings-health bar.
   - Headline insights (`core/insights.headline_insights`).
   - Monthly trend (income/expenses/savings by month).
   - Category breakdown: expense pie + table with top-3 highlight cards and a
     month filter.
   - **NEW:** each expense category expands to a per-merchant sub-breakdown
     (see §3).
3. **📅 Daily** — daily spending chart with threshold line + status metrics,
   daily summary table, and per-day transaction drilldown (ports
   `pages/5_Daily_Spending.py`). **Folds in manual Categorize:** the
   transaction tables allow inline editing of a transaction's Category; edits
   set `Category_Source = "manual"` and are preserved across re-categorization.
4. **📥 Export** — Excel (3-sheet) + CSV download (ports `pages/7_Export.py`).

### 3. New feature: per-merchant breakdown within a category

- New pure module `core/merchants.py` with `extract_merchant(description: str)
  -> str`.
- Heuristic:
  1. Upper-case and trim.
  2. Split on common delimiters (`/`, `-`, `|`, `:`, multiple spaces).
  3. Drop tokens that are payment-rail/noise keywords (UPI, POS, NEFT, IMPS,
     RTGS, ACH, ATM, NACH, ECS, MMT, PCD, VPS, etc.), purely numeric tokens,
     date-like tokens, and ref-id-like tokens (alphanumeric containing digits).
  4. Join the first 1–2 surviving alphabetic tokens as the merchant; fall back
     to the first non-empty token, else `"Unknown"`.
  5. Return a Title-Cased display string (e.g. `Swiggy Instamart`,
     `Zepto Marketplace`).
- New analyzer helper `merchant_totals(df, category, month=None)` returning a
  frame of (Merchant, Total, Count) sorted by Total desc, restricted to expense
  rows of the given category.
- In the Insights tab, each expense category row/expander shows this sub-table.
- Best-effort and approximate on messy narrations; covered by unit tests for
  representative Indian/UK narration formats.

### 4. Dark mode

- Add `.streamlit/config.toml`:
  ```toml
  [theme]
  base = "dark"
  primaryColor = "#e50914"        # accent
  backgroundColor = "#141414"
  secondaryBackgroundColor = "#1f1f1f"
  textColor = "#f5f5f5"
  ```
- Add a small chart-theming helper (e.g. `views/_charts.py` or inline) that
  applies a dark Plotly template with transparent paper/plot backgrounds so
  charts blend with the dark UI. Existing accent colours (#3498db, #e74c3c)
  read fine on dark and are retained.

### 5. Code structure

- New `views/` package; each module exposes a `render(...)` function:
  - `views/upload.py`
  - `views/insights.py`
  - `views/daily.py`
  - `views/export.py`
  - `views/settings_rules.py`
- `app.py` becomes the shell: `set_page_config`, `init_session_state`, header
  bar + gear popover (`views/settings_rules.render`), then the unlocking
  `st.tabs` calling the four render functions.
- `core/` and `utils/` unchanged except: **add** `core/merchants.py` and the
  `merchant_totals` helper in `core/analyzer.py`.
- Old `pages/*.py` files removed once their logic is ported into `views/`.
- Session-state contract (`utils/state.py`) unchanged.

## Data flow

Upload tab → `clean()` → `apply_rules()` → `st.session_state.categorized_df`
→ `st.rerun()` (tabs unlock) → Insights/Daily/Export read `categorized_df`;
Settings/Rules popover can mutate settings/rules and call `recategorize()`.

## Error handling

- Upload: existing try/except around file read and processing; user-facing
  `st.error` messages retained.
- Page guards become unnecessary for unlocked tabs (they only render when data
  exists), but each render function still tolerates an empty/missing frame
  defensively.
- `extract_merchant` never raises: returns `"Unknown"` for empty/garbage input.

## Testing

- Keep existing `tests/test_insights.py` green.
- Add `tests/test_merchants.py`: `extract_merchant` over representative
  narrations (UPI/Swiggy Instamart, POS/Zepto, NEFT salary, ATM withdrawal,
  empty/garbage → "Unknown").
- Add a test for `merchant_totals` grouping/sorting on a small frame.

## Out of scope (YAGNI)

- No new persistence backends, auth, or multi-file merging.
- No ML categorization; rules stay keyword-based.
- No editable merchant aliases UI (heuristic only) in this iteration.

## Risks / notes

- `st.tabs` renders all tab bodies each run; the unlock behaviour is achieved by
  conditionally rendering a single Upload tab vs. the full set, not by disabling
  tabs.
- Inline category editing in the Daily tab uses `st.data_editor`; writing edits
  back to `categorized_df` must map edited rows by a stable index.
- The working tree is not a git repo, so the spec is saved but not committed.
