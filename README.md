# Personal Finance Analyser

A Streamlit web app for analysing personal bank statements. Upload a CSV or Excel file exported from your bank, and the app automatically categorizes transactions and gives you a clear picture of your income, spending, and savings.

## What it does

### Upload
- Accepts CSV and Excel (.xlsx / .xls) bank statements
- Auto-detects common column names (Date, Description, Debit, Credit, Balance) from a wide range of bank formats
- Lets you manually remap columns if auto-detection misses any
- Cleans and parses the data before processing

### Insights & Categories
- **KPI summary**: total income, total expenses, net savings, and savings rate at a glance
- **Savings health bar**: rates your financial health (Poor → Good → Excellent)
- **Smart insights**: automatically flags things like largest spending category, month-over-month changes, and top merchants
- **Monthly trend chart**: grouped bar chart of income vs expenses with a savings line overlay
- **Category breakdown**: pie chart + table showing what percentage of spend went to each category, filterable by month
- **Merchant drill-down**: expand any category to see individual merchant totals within it

### Daily View
- Day-by-day breakdown showing total debits, credits, transaction count, and top spending category per day
- Filterable by month

### Export
- **Excel workbook** with three sheets: all transactions (with categories), monthly summary, and category breakdown
- **CSV** of all categorized transactions

### Settings & Rules
- Configure the currency symbol (defaults to ₹)
- Full rules editor to add, edit, or remove categorization rules
- Rules use keyword matching (contains / starts_with / exact) with a priority order
- Comes with 130+ built-in rules covering groceries, dining, transport, subscriptions, shopping, utilities, rent/EMI, health, education, entertainment, and more
- User-defined rules are saved locally and persist across sessions

## Tech stack

| Layer | Library |
|---|---|
| UI | [Streamlit](https://streamlit.io) |
| Data processing | [pandas](https://pandas.pydata.org) |
| Charts | [Plotly](https://plotly.com/python/) |
| Excel export | [XlsxWriter](https://xlsxwriter.readthedocs.io) / [openpyxl](https://openpyxl.readthedocs.io) |
| Python | 3.12+ |

## Running the app

Install dependencies (uses [uv](https://docs.astral.sh/uv/)):

```bash
uv sync
```

Start the app:

```bash
uv run streamlit run app.py
```

The app opens at `http://localhost:8501`.

## Project structure

```
financial analysis app/
├── app.py                  # Entry point and page layout
├── core/
│   ├── analyzer.py         # KPI computation and aggregations
│   ├── categorizer.py      # Keyword-rule matching engine
│   ├── cleaner.py          # Raw data parsing and normalization
│   ├── exporter.py         # Excel and CSV export logic
│   ├── insights.py         # Automated insight generation
│   └── merchants.py        # Merchant name extraction from descriptions
├── views/
│   ├── upload.py           # Upload and column-mapping UI
│   ├── insights.py         # Insights & Categories view
│   ├── daily.py            # Daily breakdown view
│   ├── export.py           # Export view
│   ├── rules_editor.py     # Rules editor modal
│   └── settings_rules.py   # Settings popover
├── utils/
│   ├── rules_store.py      # Load/save categorization rules
│   ├── settings_store.py   # Load/save app settings
│   └── state.py            # Streamlit session state helpers
└── data/
    ├── default_rules.json  # Built-in categorization rules
    ├── user_rules.json     # User-defined rules (auto-created)
    └── settings.json       # Saved settings (auto-created)
```

## Supported bank statement formats

Any CSV or Excel export that has columns for date, transaction description, debit amount, and credit amount will work. The column mapper handles common naming variations such as:

- Date: `Transaction Date`, `Txn Date`, `Value Date`, `Post Date`
- Description: `Narration`, `Particulars`, `Narrative`, `Details`, `Memo`, `Remarks`
- Debit: `Withdrawal`, `Debit Amount`, `DR Amount`, `Out`, `Payment`
- Credit: `Deposit`, `Credit Amount`, `CR Amount`, `In`, `Receipt`
## Example sheet
https://docs.google.com/spreadsheets/d/1GOj450pdYlPZnfpcdGMrc5L61wWOyWH9_xTNL1HDNvM/edit?gid=1410867265#gid=1410867265
