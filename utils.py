"""
Utility functions for Institute Management System:
- Currency and Number to Words converter
- Receipt number generator
- CSV & Excel export helpers
- Date and currency formatting
"""

import csv
import io
import re
import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter


def format_currency(amount, symbol="₹"):
    """Format float amount into currency string with commas."""
    if amount is None:
        amount = 0.0
    try:
        amount = float(amount)
        # Indian comma format or standard format
        return f"{symbol} {amount:,.2f}"
    except (ValueError, TypeError):
        return f"{symbol} 0.00"


def number_to_words_inr(amount):
    """
    Convert numerical amount into Indian English Words (Rupees and Paise).
    E.g., 25500.50 -> 'Rupees Twenty Five Thousand Five Hundred and Fifty Paise Only'
    """
    if amount is None:
        return "Zero Rupees Only"
    
    try:
        amount = round(float(amount), 2)
    except (ValueError, TypeError):
        return "Zero Rupees Only"

    if amount < 0:
        return "Negative " + number_to_words_inr(abs(amount))
    
    if amount == 0:
        return "Zero Rupees Only"

    ones = [
        "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
        "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
        "Seventeen", "Eighteen", "Nineteen"
    ]
    tens = [
        "", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"
    ]

    def two_digits(n):
        if n == 0:
            return ""
        elif n < 20:
            return ones[n]
        else:
            t = tens[n // 10]
            o = ones[n % 10]
            return f"{t} {o}".strip()

    def three_digits(n):
        hundreds = n // 100
        rest = n % 100
        parts = []
        if hundreds > 0:
            parts.append(f"{ones[hundreds]} Hundred")
        if rest > 0:
            parts.append(two_digits(rest))
        return " ".join(parts)

    int_part = int(amount)
    paise_part = int(round((amount - int_part) * 100))

    if int_part == 0:
        words = []
    else:
        # Indian numbering system: Crores, Lakhs, Thousands, Hundreds
        crores = int_part // 10000000
        rem_cr = int_part % 10000000

        lakhs = rem_cr // 100000
        rem_lk = rem_cr % 100000

        thousands = rem_lk // 1000
        rem_th = rem_lk % 1000

        parts = []
        if crores > 0:
            parts.append(f"{three_digits(crores)} Crore")
        if lakhs > 0:
            parts.append(f"{two_digits(lakhs)} Lakh")
        if thousands > 0:
            parts.append(f"{two_digits(thousands)} Thousand")
        if rem_th > 0:
            parts.append(three_digits(rem_th))

        words = parts

    result_words = " ".join(words).strip()
    if not result_words:
        result_words = "Zero"

    paise_words = ""
    if paise_part > 0:
        paise_words = f" and {two_digits(paise_part)} Paise"

    return f"Rupees {result_words}{paise_words} Only"


def generate_receipt_no(last_id=1, prefix="REC"):
    """Generate sequential unique receipt number, e.g., REC-2026-0001."""
    year = datetime.datetime.now().year
    return f"{prefix}-{year}-{last_id:04d}"


def export_to_csv(headers, rows, filename):
    """
    Generate CSV file bytes with UTF-8-sig (for Excel compatibility).
    """
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    
    # Encode as UTF-8 BOM so Excel opens it with proper symbols like ₹
    return output.getvalue().encode('utf-8-sig')


def export_to_excel(title, headers, rows, filename, summary_rows=None):
    """
    Generate a styled .xlsx workbook using openpyxl.
    """
    wb = Workbook()
    ws = wb.active
    # Sanitize sheet title (Excel forbids: * ? : / \ [ ] and max 31 chars)
    sanitized_sheet_name = re.sub(r'[*?:/\\\[\]]', '', title)[:30].strip()
    ws.title = sanitized_sheet_name or "Report"
    ws.views.sheetView[0].showGridLines = True

    # Title styling
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
    title_cell = ws.cell(row=1, column=1, value=title.upper())
    title_cell.font = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
    title_cell.fill = PatternFill(start_color="1E3C72", end_color="1E3C72", fill_type="solid")
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 35

    # Subtitle with timestamp
    generated_text = f"Report Generated On: {datetime.datetime.now().strftime('%d-%b-%Y %I:%M %p')}"
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(headers))
    sub_cell = ws.cell(row=2, column=1, value=generated_text)
    sub_cell.font = Font(name="Calibri", size=9, italic=True, color="555555")
    sub_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[2].height = 20

    # Header Row
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="2A5298", end_color="2A5298", fill_type="solid")
    thin_border = Border(
        left=Side(style='thin', color='DDDDDD'),
        right=Side(style='thin', color='DDDDDD'),
        top=Side(style='thin', color='DDDDDD'),
        bottom=Side(style='thin', color='DDDDDD')
    )

    ws.row_dimensions[3].height = 25
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=3, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border

    # Data Rows
    current_row = 4
    alt_fill = PatternFill(start_color="F8F9FA", end_color="F8F9FA", fill_type="solid")
    regular_font = Font(name="Calibri", size=10)

    for row_data in rows:
        ws.row_dimensions[current_row].height = 20
        for col_idx, val in enumerate(row_data, 1):
            cell = ws.cell(row=current_row, column=col_idx, value=val)
            cell.font = regular_font
            cell.border = thin_border
            if current_row % 2 == 0:
                cell.fill = alt_fill

            # Check if numeric
            if isinstance(val, (int, float)):
                cell.alignment = Alignment(horizontal="right", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")
        current_row += 1

    # Summary rows (if provided)
    if summary_rows:
        summary_font = Font(name="Calibri", size=10, bold=True)
        summary_fill = PatternFill(start_color="E9ECEF", end_color="E9ECEF", fill_type="solid")
        for s_row in summary_rows:
            ws.row_dimensions[current_row].height = 22
            for col_idx, val in enumerate(s_row, 1):
                cell = ws.cell(row=current_row, column=col_idx, value=val)
                cell.font = summary_font
                cell.fill = summary_fill
                cell.border = thin_border
                if isinstance(val, (int, float)):
                    cell.alignment = Alignment(horizontal="right", vertical="center")
            current_row += 1

    # Auto-adjust column widths
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            # Skip merged title rows
            if cell.row in [1, 2]:
                continue
            val_str = str(cell.value or "")
            if len(val_str) > max_len:
                max_len = len(val_str)
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output.getvalue()
