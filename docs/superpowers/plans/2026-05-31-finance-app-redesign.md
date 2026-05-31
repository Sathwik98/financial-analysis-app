# Personal Finance Analyser Redesign — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Convert the 8-page sidebar Streamlit finance app into a dark-mode, 4-tab flow with a Netflix-style top settings/rules menu and a new per-merchant breakdown inside each spending category.

**Architecture:** `app.py` becomes a shell (dark theme + header bar + ⚙️ popover + unlocking `st.tabs`). Each former page's body moves into a `views/<name>.py` module exposing `render(...)`. `core/` and `utils/` are reused unchanged except a new `core/merchants.py` and a `merchant_totals()` helper in `core/analyzer.py`. Pure logic is TDD'd; views get import smoke-tests + a manual app run.

**Tech Stack:** Python 3.12, Streamlit ≥1.35, pandas, plotly, pytest, uv.

**Working directory:** `c:\Users\Radha.Pabbisetty\Documents\VibeCoding\financial analysis app`. All paths below are relative to it. Run Python via the project venv: `uv run <cmd>` (or `.venv\Scripts\python`).

---

## File Structure

**Create:**
- `.streamlit/config.toml` — dark theme.
- `views/__init__.py`
- `views/_charts.py` — shared dark Plotly helper.
- `views/upload.py` — `render()` (ports `pages/1_Upload.py`).
- `views/insights.py` — `render(df, currency)` (Dashboard + Monthly Summary + Category Breakdown + merchant drilldown).
- `views/daily.py` — `render(df, currency)` (Daily Spending + inline manual categorize).
- `views/export.py` — `render(df)` (ports `pages/7_Export.py`).
- `views/settings_rules.py` — `render()` (gear popover: Settings + Rules CRUD).
- `core/merchants.py` — `extract_merchant()`.
- `tests/test_merchants.py`, `tests/test_merchant_totals.py`, `tests/test_views_import.py`.

**Modify:**
- `app.py` — replace `st.navigation` router with shell + unlocking tabs.
- `core/analyzer.py` — add `merchant_totals()`.

**Delete (after porting):**
- `pages/0_Dashboard.py`, `pages/1_Upload.py`, `pages/2_Categorize.py`, `pages/3_Monthly_Summary.py`, `pages/4_Category_Breakdown.py`, `pages/5_Daily_Spending.py`, `pages/6_Rules_Manager.py`, `pages/7_Export.py`.

---

## Task 0: Initialize git for checkpointing

**Files:** repo root.

- [ ] **Step 1: Init repo and ignore venv/caches**

Create `.gitignore`:

```gitignore
.venv/
__pycache__/
.pytest_cache/
*.pyc
```

- [ ] **Step 2: Initial commit**

```bash
git init
git add .gitignore app.py core utils pages data tests pyproject.toml uv.lock .python-version docs
git commit -m "chore: baseline before dark-mode tab redesign"
```

Expected: commit succeeds. If `git init` is undesired, skip Task 0 and drop all later commit steps.

---

## Task 1: Dark theme + shared chart helper

**Files:**
- Create: `.streamlit/config.toml`
- Create: `views/__init__.py`, `views/_charts.py`

- [ ] **Step 1: Write the dark theme config**

`.streamlit/config.toml`:

```toml
[theme]
base = "dark"
primaryColor = "#e50914"
backgroundColor = "#141414"
secondaryBackgroundColor = "#1f1f1f"
textColor = "#f5f5f5"
font = "sans serif"
```

- [ ] **Step 2: Create the views package marker**

`views/__init__.py`:

```python
"""View modules: each exposes a render() function used by app.py."""
```

- [ ] **Step 3: Write the dark Plotly helper**

`views/_charts.py`:

```python
"""Shared helpers to keep Plotly figures consistent with the dark UI."""

from __future__ import annotations

import plotly.graph_objects as go

DARK_LAYOUT = dict(
    template="plotly_dark",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#f5f5f5"),
)


def style_dark(fig: go.Figure, **layout_overrides) -> go.Figure:
    """Apply the shared dark layout (transparent bg) to a Plotly figure."""
    fig.update_layout(**DARK_LAYOUT, **layout_overrides)
    return fig
```

- [ ] **Step 4: Smoke-check the helper imports**

Run: `uv run python -c "from views._charts import style_dark; import plotly.graph_objects as go; style_dark(go.Figure()); print('ok')"`
Expected: prints `ok`.

- [ ] **Step 5: Commit**

```bash
git add .streamlit/config.toml views/__init__.py views/_charts.py
git commit -m "feat: dark theme config and shared plotly dark helper"
```

---

## Task 2: Merchant extraction (TDD)

**Files:**
- Create: `core/merchants.py`
- Test: `tests/test_merchants.py`

- [ ] **Step 1: Write the failing test**

`tests/test_merchants.py`:

```python
from core.merchants import extract_merchant


def test_upi_swiggy_instamart():
    desc = "UPI/SWIGGY INSTAMART/4567890123/Payment to merchant"
    assert extract_merchant(desc) == "Swiggy Instamart"


def test_pos_zepto_marketplace():
    desc = "POS 5239 ZEPTO MARKETPLACE BANGALORE"
    assert extract_merchant(desc) == "Zepto Marketplace"


def test_neft_salary_drops_rail_and_refs():
    desc = "NEFT-CITI0001234-ACME CORP SALARY"
    assert extract_merchant(desc) == "Acme Corp"


def test_plain_merchant():
    assert extract_merchant("ZOMATO ONLINE ORDER") == "Zomato Online"


def test_empty_returns_unknown():
    assert extract_merchant("") == "Unknown"
    assert extract_merchant("   ") == "Unknown"


def test_only_noise_returns_unknown():
    assert extract_merchant("UPI/123456/0099887766") == "Unknown"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_merchants.py -v`
Expected: FAIL (`ModuleNotFoundError: core.merchants`).

- [ ] **Step 3: Write the implementation**

`core/merchants.py`:

```python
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
    "MERCHANT", "ONLINE", "PURCHASE", "CARD", "DEBIT", "CREDIT", "BIL",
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_merchants.py -v`
Expected: all 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add core/merchants.py tests/test_merchants.py
git commit -m "feat: add extract_merchant heuristic with tests"
```

---

## Task 3: `merchant_totals` analyzer helper (TDD)

**Files:**
- Modify: `core/analyzer.py` (append new function)
- Test: `tests/test_merchant_totals.py`

- [ ] **Step 1: Write the failing test**

`tests/test_merchant_totals.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_merchant_totals.py -v`
Expected: FAIL (`ImportError: cannot import name 'merchant_totals'`).

- [ ] **Step 3: Implement the helper**

Append to `core/analyzer.py` (after the existing imports add `from core.merchants import extract_merchant` near the top of the file, and append this function at the end):

```python
def merchant_totals(
    df: pd.DataFrame, category: str, month: str | None = None
) -> pd.DataFrame:
    """
    Break a single expense category down by detected merchant.

    Returns columns: Merchant, Total, Count — sorted by Total desc.
    Restricted to expense rows (Amount < 0) of the given category.
    """
    filtered = _filter_month(df, month)
    rows = filtered[(filtered["Amount"] < 0) & (filtered["Category"] == category)]

    if rows.empty:
        return pd.DataFrame(columns=["Merchant", "Total", "Count"])

    work = rows.copy()
    work["Merchant"] = work["Description"].apply(extract_merchant)
    grp = (
        work.groupby("Merchant")
        .agg(Total=("Amount", lambda s: float(s.abs().sum())), Count=("Amount", "count"))
        .reset_index()
    )
    grp["Count"] = grp["Count"].astype(int)
    return grp.sort_values("Total", ascending=False).reset_index(drop=True)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_merchant_totals.py -v`
Expected: all 3 tests PASS.

- [ ] **Step 5: Run the full suite (regression check)**

Run: `uv run pytest -q`
Expected: all tests pass (existing `test_insights.py` + the two new files).

- [ ] **Step 6: Commit**

```bash
git add core/analyzer.py tests/test_merchant_totals.py
git commit -m "feat: add merchant_totals category drilldown helper"
```

---

## Task 4: Upload view

**Files:**
- Create: `views/upload.py`

This ports `pages/1_Upload.py` into a `render()` function. Keep CSV + Excel. Drop the `st.page_link` navigation footer (tabs replace it).

- [ ] **Step 1: Write `views/upload.py`**

```python
"""Upload view — read a CSV/Excel statement, map columns, clean + categorize."""

import streamlit as st
import pandas as pd

from utils.state import clear_data
from utils.rules_store import load_rules
from core.cleaner import clean
from core.categorizer import apply_rules

COLUMN_ALIASES = {
    "date": ["transaction date", "txn date", "value date", "post date", "date"],
    "description": ["narration", "particulars", "narrative", "details", "memo",
                    "description", "transaction description", "remarks"],
    "debit": ["withdrawal", "debit amount", "dr amount", "out", "payment",
              "debit", "dr", "withdrawals"],
    "credit": ["deposit", "credit amount", "cr amount", "in", "receipt",
               "credit", "cr", "deposits"],
    "balance": ["running balance", "available balance", "closing balance",
                "balance", "bal"],
}


def auto_map_columns(df_columns: list[str]) -> dict:
    mapping = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        for col in df_columns:
            if col.strip().lower() in aliases:
                mapping[canonical] = col
                break
    return mapping


def render() -> None:
    st.subheader("📂 Upload Bank Statement")
    st.caption("Upload a CSV or Excel file containing your bank transactions.")

    uploaded_file = st.file_uploader(
        "Choose a file", type=["csv", "xlsx", "xls"],
        help="Supports CSV and Excel (.xlsx, .xls) files",
    )
    if uploaded_file is None:
        return

    if st.session_state.get("upload_filename") != uploaded_file.name:
        clear_data()
        st.session_state["upload_filename"] = uploaded_file.name

    try:
        if uploaded_file.name.lower().endswith(".csv"):
            raw_df = pd.read_csv(uploaded_file, sep=None, engine="python",
                                 encoding_errors="replace")
        else:
            raw_df = pd.read_excel(uploaded_file)
        st.session_state["raw_df"] = raw_df
    except Exception as e:
        st.error(f"Could not read file: {e}")
        return

    st.success(f"Loaded **{uploaded_file.name}** — {len(raw_df)} rows, "
               f"{len(raw_df.columns)} columns")

    with st.expander("Preview raw data (first 5 rows)", expanded=False):
        st.dataframe(raw_df.head(), use_container_width=True)

    st.markdown("##### Column Mapping")
    auto_map = auto_map_columns(list(raw_df.columns))
    col_options = ["(not available)"] + list(raw_df.columns)

    def _idx(key):
        return col_options.index(auto_map.get(key, "(not available)"))

    col_a, col_b = st.columns(2)
    with col_a:
        date_col = st.selectbox("Date column *", col_options, index=_idx("date"), key="map_date")
        desc_col = st.selectbox("Description column *", col_options, index=_idx("description"), key="map_desc")
        debit_col = st.selectbox("Debit / Withdrawal column *", col_options, index=_idx("debit"), key="map_debit")
    with col_b:
        credit_col = st.selectbox("Credit / Deposit column *", col_options, index=_idx("credit"), key="map_credit")
        balance_col = st.selectbox("Balance column (optional)", col_options, index=_idx("balance"), key="map_balance")

    column_map = {}
    for key, val in [("date", date_col), ("description", desc_col),
                     ("debit", debit_col), ("credit", credit_col),
                     ("balance", balance_col)]:
        if val != "(not available)":
            column_map[key] = val

    missing = {"date", "description", "debit", "credit"} - set(column_map.keys())
    if missing:
        st.warning(f"Please map the required columns: {', '.join(sorted(missing))}")
        return

    if st.button("🚀 Process Statement", type="primary", use_container_width=True):
        with st.spinner("Cleaning and categorizing transactions..."):
            try:
                clean_df = clean(raw_df, column_map)
                st.session_state["clean_df"] = clean_df
                st.session_state["column_map"] = column_map
                rules = load_rules()
                st.session_state["rules"] = rules
                st.session_state["categorized_df"] = apply_rules(clean_df, rules)
                st.session_state["_just_processed"] = len(st.session_state["categorized_df"])
                st.rerun()
            except ValueError as e:
                st.error(f"Processing failed: {e}")
            except Exception as e:
                st.error(f"Unexpected error: {e}")
                raise
```

- [ ] **Step 2: Smoke-check it imports**

Run: `uv run python -c "import views.upload as v; assert callable(v.render); print('ok')"`
Expected: prints `ok`.

- [ ] **Step 3: Commit**

```bash
git add views/upload.py
git commit -m "feat: upload view (CSV+Excel) ported to render()"
```

---

## Task 5: Settings & Rules view (gear popover)

**Files:**
- Create: `views/settings_rules.py`

Combines the old Rules Manager + settings into one popover body with two sub-tabs. Re-categorizes in place when rules change.

- [ ] **Step 1: Write `views/settings_rules.py`**

```python
"""Settings & Rules — rendered inside the top-right ⚙️ popover."""

import streamlit as st
import pandas as pd

from utils.settings_store import load_settings, save_settings
from utils.rules_store import load_rules, save_user_rules, get_all_categories
from utils.state import has_data
from core.categorizer import recategorize


def _render_settings() -> None:
    settings = load_settings()
    st.text_input("Currency symbol", value=settings.get("currency_symbol", "₹"),
                  key="set_currency")
    st.number_input("Daily spending limit", min_value=0.0,
                    value=float(settings.get("daily_threshold", 2000.0)),
                    step=100.0, key="set_daily")
    st.slider("Near-limit warning (%)", min_value=50, max_value=100,
              value=int(settings.get("near_limit_pct", 80)), key="set_near")
    if st.button("Save settings", type="primary", use_container_width=True):
        settings["currency_symbol"] = st.session_state["set_currency"] or "₹"
        settings["daily_threshold"] = float(st.session_state["set_daily"])
        settings["near_limit_pct"] = int(st.session_state["set_near"])
        save_settings(settings)
        st.success("Saved.")
        st.rerun()


def _render_rules() -> None:
    st.caption("Edit keyword rules. Saving re-categorizes loaded data.")
    rules = load_rules()
    rules_df = pd.DataFrame(rules)[["keyword", "category", "match_type", "priority"]]
    edited = st.data_editor(
        rules_df, num_rows="dynamic", use_container_width=True, key="rules_editor",
        column_config={
            "category": st.column_config.SelectboxColumn("category", options=get_all_categories()),
            "match_type": st.column_config.SelectboxColumn(
                "match_type", options=["contains", "starts_with", "exact"]),
        },
    )
    if st.button("Save rules", type="primary", use_container_width=True):
        clean_rules = edited.dropna(subset=["keyword", "category"]).to_dict("records")
        for r in clean_rules:
            r["priority"] = int(r["priority"]) if pd.notna(r.get("priority")) else 999
        save_user_rules(clean_rules)
        if has_data():
            st.session_state["categorized_df"] = recategorize(
                st.session_state["categorized_df"], load_rules())
        st.success("Rules saved and applied.")
        st.rerun()


def render() -> None:
    with st.popover("⚙️ Settings & Rules", use_container_width=False):
        tab_settings, tab_rules = st.tabs(["Settings", "Rules"])
        with tab_settings:
            _render_settings()
        with tab_rules:
            _render_rules()
```

> Note: `save_user_rules` overwrites `user_rules.json` with the full edited set. This means defaults edited in the table become user rules — acceptable for this app. The default file is never modified.

- [ ] **Step 2: Smoke-check it imports**

Run: `uv run python -c "import views.settings_rules as v; assert callable(v.render); print('ok')"`
Expected: prints `ok`.

- [ ] **Step 3: Commit**

```bash
git add views/settings_rules.py
git commit -m "feat: settings+rules gear popover view"
```

---

## Task 6: Insights & Categories view

**Files:**
- Create: `views/insights.py`

Folds Dashboard KPIs/insights + Monthly Summary + Category Breakdown, plus the new per-merchant drilldown.

- [ ] **Step 1: Write `views/insights.py`**

```python
"""Insights & Categories view — KPIs, insights, monthly trend, category breakdown."""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from core.analyzer import kpi_metrics, monthly_summary, category_totals, merchant_totals
from core.insights import savings_health, headline_insights
from views._charts import style_dark


def _kpis_and_insights(df, currency):
    kpis = kpi_metrics(df)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Income", f"{currency}{kpis['total_income']:,.2f}")
    c2.metric("Total Expenses", f"{currency}{kpis['total_expenses']:,.2f}")
    c3.metric("Net Savings", f"{currency}{kpis['net_savings']:,.2f}",
              delta=f"{kpis['savings_rate_pct']:.1f}% savings rate",
              delta_color="normal" if kpis["net_savings"] >= 0 else "inverse")
    c4.metric("Transactions", f"{kpis['transaction_count']:,}",
              delta=f"{kpis['months_covered']} month(s)", delta_color="off")

    health = savings_health(kpis)
    st.markdown(f"#### {health['emoji']} Savings health: **{health['label']}** "
                f"({health['rate']:.1f}% rate)")
    st.progress(health["progress"])

    st.subheader("✨ Insights")
    insights = headline_insights(df, currency=currency)
    if insights:
        renderer = {"good": st.success, "warn": st.warning, "bad": st.error, "info": st.info}
        cols = st.columns(min(3, len(insights)))
        for i, item in enumerate(insights):
            with cols[i % len(cols)]:
                renderer.get(item["tone"], st.info)(
                    f"{item['icon']} **{item['title']}**\n\n{item['body']}")
    else:
        st.caption("Not enough data yet for insights.")


def _monthly_trend(df, currency):
    summary = monthly_summary(df)
    if summary.empty:
        return
    st.subheader("📊 Monthly Trend")
    fig = go.Figure()
    fig.add_trace(go.Bar(x=summary["Month"], y=summary["Income"], name="Income",
                         marker_color="#2ecc71"))
    fig.add_trace(go.Bar(x=summary["Month"], y=summary["Expenses"], name="Expenses",
                         marker_color="#e74c3c"))
    fig.add_trace(go.Scatter(x=summary["Month"], y=summary["Savings"], name="Savings",
                             mode="lines+markers", line=dict(color="#3498db", width=2)))
    style_dark(fig, barmode="group", height=320, margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(summary, use_container_width=True, hide_index=True)


def _category_breakdown(df, currency):
    st.subheader("🥧 Category Breakdown")
    months = ["All months"] + sorted(df["Month"].unique().tolist())
    selected = st.selectbox("Month", months, key="insights_cat_month")
    month_filter = None if selected == "All months" else selected

    expense_df, income_df = category_totals(df, month=month_filter)
    if expense_df.empty:
        st.info("No expense data for the selected period.")
        return

    medals = ["🥇", "🥈", "🥉"]
    top3 = expense_df.head(3).reset_index(drop=True)
    hl = st.columns(len(top3))
    for i, row in top3.iterrows():
        hl[i].metric(f"{medals[i]} {row['Category']}", f"{currency}{row['Total']:,.0f}",
                     delta=f"{row['Pct_of_Total']:.0f}% of spend", delta_color="off")

    left, right = st.columns([1, 1])
    with left:
        fig = px.pie(expense_df, values="Total", names="Category",
                     title="Expense Distribution", hole=0.35)
        fig.update_traces(textposition="inside", textinfo="percent+label",
                          hovertemplate="<b>%{label}</b><br>" + currency +
                          "%{value:,.2f}<br>%{percent}<extra></extra>")
        style_dark(fig, height=400)
        st.plotly_chart(fig, use_container_width=True)
    with right:
        max_pct = float(expense_df["Pct_of_Total"].max()) or 100.0
        st.dataframe(expense_df, use_container_width=True, hide_index=True,
                     column_config={
                         "Total": st.column_config.NumberColumn("Total", format=f"{currency}%.0f"),
                         "Count": st.column_config.NumberColumn("Txns"),
                         "Pct_of_Total": st.column_config.ProgressColumn(
                             "% of Total", format="%.1f%%", min_value=0.0, max_value=max_pct),
                     })

    st.markdown("##### 🔎 Merchant breakdown by category")
    st.caption("Expand a category to see spend grouped by detected merchant.")
    for _, row in expense_df.iterrows():
        cat = row["Category"]
        with st.expander(f"{cat} — {currency}{row['Total']:,.0f}"):
            mt = merchant_totals(df, category=cat, month=month_filter)
            if mt.empty:
                st.caption("No merchant detail available.")
            else:
                disp = mt.copy()
                disp["Total"] = disp["Total"].apply(lambda x: f"{currency}{x:,.0f}")
                st.dataframe(disp, use_container_width=True, hide_index=True)

    if not income_df.empty:
        st.divider()
        st.subheader("💰 Income by Category")
        inc = income_df.copy()
        inc["Total"] = inc["Total"].apply(lambda x: f"{currency}{x:,.2f}")
        inc["Pct_of_Total"] = inc["Pct_of_Total"].apply(lambda x: f"{x:.1f}%")
        st.dataframe(inc.rename(columns={"Pct_of_Total": "% of Total"}),
                     use_container_width=True, hide_index=True)


def render(df, currency: str) -> None:
    _kpis_and_insights(df, currency)
    st.divider()
    _monthly_trend(df, currency)
    st.divider()
    _category_breakdown(df, currency)
```

- [ ] **Step 2: Smoke-check it imports**

Run: `uv run python -c "import views.insights as v; assert callable(v.render); print('ok')"`
Expected: prints `ok`.

- [ ] **Step 3: Commit**

```bash
git add views/insights.py
git commit -m "feat: insights+categories view with merchant drilldown"
```

---

## Task 7: Daily view (with inline categorize)

**Files:**
- Create: `views/daily.py`

Ports `pages/5_Daily_Spending.py` and folds in manual category editing via `st.data_editor`. Edited categories set `Category_Source="manual"` on `categorized_df`.

- [ ] **Step 1: Write `views/daily.py`**

```python
"""Daily view — daily spend trend, threshold status, drilldown + inline categorize."""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from utils.settings_store import load_settings
from utils.rules_store import get_all_categories
from core.analyzer import daily_totals
from views._charts import style_dark


def _threshold_status(spend, threshold, near_pct):
    if threshold <= 0:
        return "—"
    ratio = spend / threshold
    if ratio > 1.0:
        return "🔴 Crossed"
    if ratio >= near_pct:
        return "🟡 Near Limit"
    return "🟢 OK"


def render(df, currency: str) -> None:
    st.subheader("📅 Daily Spending")
    settings = load_settings()
    daily_threshold = float(settings.get("daily_threshold", 2000.0))
    near_pct = settings.get("near_limit_pct", 80) / 100.0

    months = ["All months"] + sorted(df["Month"].unique().tolist())
    selected = st.selectbox("Filter by month", months, key="daily_month_filter")
    month_filter = None if selected == "All months" else selected

    daily_df = daily_totals(df, month=month_filter)
    if daily_df.empty:
        st.info("No data for the selected period.")
        return

    crossed = int((daily_df["Total_Debit"] > daily_threshold).sum()) if daily_threshold > 0 else 0
    near = int(((daily_df["Total_Debit"] >= daily_threshold * near_pct) &
                (daily_df["Total_Debit"] <= daily_threshold)).sum()) if daily_threshold > 0 else 0
    c1, c2, c3 = st.columns(3)
    c1.metric("Days Analysed", len(daily_df))
    c2.metric("🔴 Days Over Limit", crossed)
    c3.metric("🟡 Days Near Limit", near)

    if daily_threshold > 0:
        marker_colors = ["#e74c3c" if v > daily_threshold else "#3498db"
                         for v in daily_df["Total_Debit"]]
    else:
        marker_colors = "#3498db"
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=daily_df["Date"].astype(str), y=daily_df["Total_Debit"],
                             mode="lines+markers", name="Daily Spend",
                             line=dict(color="#3498db"),
                             marker=dict(size=7, color=marker_colors),
                             hovertemplate="%{x}<br>" + currency + "%{y:,.2f}<extra></extra>"))
    if daily_threshold > 0:
        fig.add_hline(y=daily_threshold, line_dash="dash", line_color="red",
                      annotation_text=f"Threshold: {currency}{daily_threshold:,.0f}")
    style_dark(fig, title="Daily Spending Trend", xaxis_title="Date",
               yaxis_title=f"Amount ({currency})", height=350)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Daily Summary Table")
    disp = daily_df.copy()
    disp["Date"] = pd.to_datetime(disp["Date"]).dt.strftime("%d %b %Y")
    disp["Total_Debit"] = disp["Total_Debit"].apply(lambda x: f"{currency}{x:,.2f}")
    disp["Total_Credit"] = disp["Total_Credit"].apply(lambda x: f"{currency}{x:,.2f}")
    disp = disp.rename(columns={"Total_Debit": "Spent", "Total_Credit": "Received",
                                "Transaction_Count": "Txns", "Top_Category": "Top Category"})
    st.dataframe(disp, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("🏷️ Transactions & Inline Categorize")
    all_dates = sorted(daily_df["Date"].unique())
    sel_date = st.selectbox("Select a date", ["Select a date..."] + [str(d) for d in all_dates],
                            key="drilldown_date")
    if sel_date == "Select a date...":
        return

    selected_date = pd.Timestamp(sel_date).date()
    mask = df["Date"].dt.date == selected_date
    day_df = df[mask].copy()
    day_spend = float(day_df["Debit"].sum())
    status = _threshold_status(day_spend, daily_threshold, near_pct)
    st.markdown(f"**{sel_date}** — spent {currency}{day_spend:,.2f} | {status}")

    editable = day_df[["Description", "Category", "Debit", "Credit"]].copy()
    edited = st.data_editor(
        editable, use_container_width=True, hide_index=False, key="day_editor",
        disabled=["Description", "Debit", "Credit"],
        column_config={"Category": st.column_config.SelectboxColumn(
            "Category", options=get_all_categories())},
    )
    if st.button("Save category changes", type="primary"):
        changed = edited["Category"] != editable["Category"]
        idx = edited.index[changed]
        if len(idx) == 0:
            st.info("No changes to save.")
        else:
            full = st.session_state["categorized_df"]
            full.loc[idx, "Category"] = edited.loc[idx, "Category"]
            full.loc[idx, "Category_Source"] = "manual"
            st.session_state["categorized_df"] = full
            st.success(f"Updated {len(idx)} transaction(s).")
            st.rerun()
```

> Note: `day_df` keeps the original `categorized_df` index (we don't reset it), so the edited rows' index labels map back into `st.session_state["categorized_df"]` directly via `full.loc[idx, ...]`.

- [ ] **Step 2: Smoke-check it imports**

Run: `uv run python -c "import views.daily as v; assert callable(v.render); print('ok')"`
Expected: prints `ok`.

- [ ] **Step 3: Commit**

```bash
git add views/daily.py
git commit -m "feat: daily view with inline manual categorize"
```

---

## Task 8: Export view

**Files:**
- Create: `views/export.py`

Ports `pages/7_Export.py` into `render(df)`.

- [ ] **Step 1: Write `views/export.py`**

```python
"""Export view — Excel (3-sheet) and CSV downloads."""

import streamlit as st

from core.analyzer import monthly_summary, category_totals
from core.exporter import to_excel, to_csv


def render(df) -> None:
    st.subheader("📥 Export Data")
    st.caption("Download your analysed financial data.")

    filename_stem = (st.session_state.get("upload_filename", "statement")
                     .replace(" ", "_").rsplit(".", 1)[0])
    monthly_df = monthly_summary(df)
    expense_df, _ = category_totals(df)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### 📊 Excel (Recommended)")
        st.markdown("- **Transactions** — full categorized data\n"
                    "- **Monthly Summary**\n- **Category Breakdown**")
        with st.spinner("Preparing Excel..."):
            xl_bytes = to_excel(df, monthly_df, expense_df)
        st.download_button("⬇️ Download Excel", data=xl_bytes,
                           file_name=f"{filename_stem}_analysis.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           type="primary", use_container_width=True)
    with col2:
        st.markdown("### 📄 CSV")
        st.markdown("- All categorized transactions\n- Category + Category_Source columns")
        st.download_button("⬇️ Download CSV", data=to_csv(df),
                           file_name=f"{filename_stem}_transactions.csv",
                           mime="text/csv", use_container_width=True)

    st.divider()
    st.caption(f"Exporting {len(df)} transactions | {len(monthly_df)} months of data")
```

- [ ] **Step 2: Smoke-check it imports**

Run: `uv run python -c "import views.export as v; assert callable(v.render); print('ok')"`
Expected: prints `ok`.

- [ ] **Step 3: Commit**

```bash
git add views/export.py
git commit -m "feat: export view ported to render()"
```

---

## Task 9: App shell — header bar + unlocking tabs

**Files:**
- Modify: `app.py` (full rewrite)

- [ ] **Step 1: Rewrite `app.py`**

```python
"""
app.py — Personal Finance Analyser shell.

Dark-mode single page: a Netflix-style header (title + ⚙️ Settings & Rules
popover) over four tabs. Before a statement is processed only the Upload tab
renders; afterwards all four appear.
"""

import streamlit as st

from utils.state import init_session_state, has_data
from utils.settings_store import load_settings
from views import upload, insights, daily, export, settings_rules

st.set_page_config(page_title="Personal Finance Analyser", page_icon="💰",
                   layout="wide")

init_session_state()

# --- Header bar (title left, gear right) ---
left, right = st.columns([6, 2])
with left:
    st.title("💰 Personal Finance Analyser")
    filename = st.session_state.get("upload_filename")
    if filename and has_data():
        st.caption(f"Analysing: **{filename}**")
with right:
    st.write("")
    settings_rules.render()

st.divider()

currency = load_settings().get("currency_symbol", "₹")

if not has_data():
    # Locked state: only Upload is usable.
    (tab_upload,) = st.tabs(["📂 Upload"])
    with tab_upload:
        upload.render()
else:
    df = st.session_state["categorized_df"]
    just = st.session_state.pop("_just_processed", None)
    if just is not None:
        st.success(f"✅ Processed {just} transactions. Explore the tabs below.")
    tab_upload, tab_insights, tab_daily, tab_export = st.tabs(
        ["📂 Upload", "✨ Insights & Categories", "📅 Daily", "📥 Export"])
    with tab_upload:
        upload.render()
    with tab_insights:
        insights.render(df, currency)
    with tab_daily:
        daily.render(df, currency)
    with tab_export:
        export.render(df)
```

- [ ] **Step 2: Smoke-check the shell imports**

Run: `uv run python -c "import app; print('ok')"`
Expected: prints `ok` (Streamlit prints a bare-mode warning; that's fine).

- [ ] **Step 3: Commit**

```bash
git add app.py
git commit -m "feat: dark tabbed app shell with gear settings/rules menu"
```

---

## Task 10: Remove old pages + views import test + full verification

**Files:**
- Delete: `pages/0_Dashboard.py` … `pages/7_Export.py`
- Create: `tests/test_views_import.py`

- [ ] **Step 1: Write the views import test**

`tests/test_views_import.py`:

```python
import importlib


def test_all_views_expose_render():
    for mod_name in ["upload", "insights", "daily", "export", "settings_rules"]:
        mod = importlib.import_module(f"views.{mod_name}")
        assert callable(mod.render), f"views.{mod_name}.render missing"


def test_app_imports():
    import app  # noqa: F401
```

- [ ] **Step 2: Run it**

Run: `uv run pytest tests/test_views_import.py -v`
Expected: PASS.

- [ ] **Step 3: Delete the old page files**

```bash
git rm pages/0_Dashboard.py pages/1_Upload.py pages/2_Categorize.py pages/3_Monthly_Summary.py pages/4_Category_Breakdown.py pages/5_Daily_Spending.py pages/6_Rules_Manager.py pages/7_Export.py
```

(Keep `pages/.gitkeep` or remove the now-empty dir; either is fine.)

- [ ] **Step 4: Full test suite**

Run: `uv run pytest -q`
Expected: all pass (insights, merchants, merchant_totals, views import).

- [ ] **Step 5: Manual run + dark-mode verification**

Run: `uv run streamlit run app.py`
Verify in the browser:
1. Page is **dark** (background, tabs, tables, popover all dark).
2. Only the **Upload** tab shows initially.
3. Upload a CSV → after Process, four tabs appear and land on data.
4. Insights tab: KPIs, monthly trend chart (dark, transparent bg), category pie, and expanders show merchant breakdown (e.g. "Swiggy Instamart — ₹…").
5. Daily tab: dark chart, pick a date, change a category, Save → persists.
6. ⚙️ top-right: Settings saves currency/threshold; Rules tab edits + saves and re-categorizes.
7. Export tab: Excel + CSV download buttons work.

- [ ] **Step 6: Commit**

```bash
git add tests/test_views_import.py
git commit -m "chore: remove legacy pages, add views import test"
```

---

## Self-Review (completed by plan author)

**Spec coverage:**
- Netflix top menu (Settings+Rules) → Task 5 + Task 9 header. ✓
- 4 unlocking tabs → Task 9. ✓
- Upload CSV+Excel → Task 4. ✓
- Insights folds Dashboard+Monthly+Category → Task 6. ✓
- Per-merchant breakdown (`extract_merchant`, `merchant_totals`, UI) → Tasks 2, 3, 6. ✓
- Daily + inline categorize → Task 7. ✓
- Export → Task 8. ✓
- Full dark mode (theme + chart helper applied in every chart) → Task 1, applied in Tasks 6 & 7, verified in Task 10 Step 5. ✓
- Tests for merchant logic → Tasks 2, 3; views import → Task 10. ✓

**Placeholder scan:** No TBD/TODO; all code blocks complete.

**Type consistency:** `extract_merchant(str)->str`, `merchant_totals(df, category, month=None)` columns Merchant/Total/Count used consistently in Task 3 test and Task 6 UI. `render` signatures: `upload.render()`, `insights.render(df, currency)`, `daily.render(df, currency)`, `export.render(df)`, `settings_rules.render()` — all match app.py calls in Task 9.
