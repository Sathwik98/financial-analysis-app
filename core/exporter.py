"""
exporter.py — Export financial data to Excel or CSV formats.
"""

import io
import pandas as pd


def to_excel(
    categorized_df: pd.DataFrame,
    monthly_df: pd.DataFrame,
    category_df: pd.DataFrame,
) -> bytes:
    """
    Build a 3-sheet Excel workbook and return its bytes.

    Sheet 1 "Transactions": full categorized_df
    Sheet 2 "Monthly Summary": monthly_df
    Sheet 3 "Category Breakdown": category_df

    Formatting:
    - Bold header row on all sheets
    - Freeze top row on all sheets
    - Auto column widths (estimate based on max content length, cap at 50)
    - Number format for Amount, Debit, Credit, Income, Expenses, Savings, Total, Balance columns: #,##0.00
    """
    output = io.BytesIO()

    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        # Write sheets
        categorized_df.to_excel(writer, sheet_name="Transactions", index=False)
        monthly_df.to_excel(writer, sheet_name="Monthly Summary", index=False)
        category_df.to_excel(writer, sheet_name="Category Breakdown", index=False)

        workbook = writer.book

        # Formats
        bold_fmt = workbook.add_format({"bold": True, "bg_color": "#D9E1F2"})
        money_fmt = workbook.add_format({"num_format": "#,##0.00"})

        # Money column names that get currency formatting
        money_cols = {
            "Amount", "Debit", "Credit", "Income",
            "Expenses", "Savings", "Total", "Balance",
        }

        # Apply formatting to each sheet
        for sheet_name, df in [
            ("Transactions", categorized_df),
            ("Monthly Summary", monthly_df),
            ("Category Breakdown", category_df),
        ]:
            worksheet = writer.sheets[sheet_name]

            # Freeze top row
            worksheet.freeze_panes(1, 0)

            # Bold header row
            for col_num, col_name in enumerate(df.columns):
                worksheet.write(0, col_num, col_name, bold_fmt)

            # Auto column widths (capped at 50)
            for col_num, col_name in enumerate(df.columns):
                max_data_width = (
                    df[col_name].astype(str).str.len().max()
                    if len(df) > 0
                    else 0
                )
                max_width = max(len(str(col_name)), max_data_width)
                col_width = min(max_width + 2, 50)
                worksheet.set_column(col_num, col_num, col_width)

            # Money format — overrides width set above for numeric columns
            for col_num, col_name in enumerate(df.columns):
                if col_name in money_cols:
                    worksheet.set_column(col_num, col_num, min(15, 50), money_fmt)

    return output.getvalue()


def to_csv(categorized_df: pd.DataFrame) -> bytes:
    """
    Export categorized_df as UTF-8 encoded CSV bytes.
    Returns bytes (not str).
    """
    return categorized_df.to_csv(index=False).encode("utf-8")
