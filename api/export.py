"""Export all REDI data to an Excel workbook.

Uses the same sheet structure, columns, comments, and dropdowns as the
import template so that an exported file can be re-imported directly.
"""

import io
import datetime
from flask import Blueprint, request, send_file
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter
from api.crud import ENUM_COLUMNS
from api.import_data import (
    IMPORT_TABLES, FIELD_COMMENTS,
    BOOLEAN_COLUMNS, CURRENCY_COLUMNS, COUNTRY_COLUMNS, SUBTYPE_COLUMNS,
)
import db

bp = Blueprint("export", __name__, url_prefix="/api/export")

# ---- Styling (shared with import) ----
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
HEADER_FILL = PatternFill(start_color="1F2933", end_color="1F2933", fill_type="solid")
HEADER_ALIGNMENT = Alignment(horizontal="center", wrap_text=True)
HEADER_BORDER = Side(border_style="thin", color="D5C8B7")
NOTE_FONT = Font(italic=True, color="6B7280", size=10)


def _style_header(ws):
    for cell in ws[1]:
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = HEADER_ALIGNMENT
        cell.border = Border(
            bottom=HEADER_BORDER, top=HEADER_BORDER,
            left=HEADER_BORDER, right=HEADER_BORDER,
        )


def _auto_width(ws):
    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            val = str(cell.value) if cell.value is not None else ""
            max_len = max(max_len, len(val))
        ws.column_dimensions[col_letter].width = min(max(max_len + 2, 12), 50)


def _add_list_validation(ws, col_idx, formula, error_msg="Please select a valid option.", num_rows=1000):
    dv = DataValidation(type="list", formula1=formula, allow_blank=True)
    dv.error = error_msg
    dv.errorTitle = "Invalid Value"
    col_letter = get_column_letter(col_idx)
    dv.sqref = f"{col_letter}2:{col_letter}{num_rows}"
    ws.add_data_validation(dv)


def _get_enum_values():
    rows = db.fetch_rows("""
        SELECT 'redi.' || t.typname AS enum_name,
               array_agg(e.enumlabel ORDER BY e.enumsortorder) AS values
        FROM pg_type t
        JOIN pg_enum e ON t.oid = e.enumtypid
        JOIN pg_namespace n ON t.typnamespace = n.oid
        WHERE n.nspname = 'redi'
        GROUP BY t.typname
    """)
    return {r["enum_name"]: r["values"] for r in rows}


# Tables that have a reporting_quarter column (for quarter filtering)
_QUARTERLY_TABLES = {t[1] for t in IMPORT_TABLES if "reporting_quarter" in t[3]}


@bp.route("/quarters")
def list_quarters():
    """Return all distinct reporting quarters across quarterly tables."""
    rows = db.fetch_rows("""
        SELECT DISTINCT reporting_quarter
        FROM (
            SELECT reporting_quarter FROM redi.fund_quarterly
            UNION
            SELECT reporting_quarter FROM redi.asset_quarterly
            UNION
            SELECT reporting_quarter FROM redi.loan_investment_quarterly
            UNION
            SELECT reporting_quarter FROM redi.portfolio_asset_quarterly
        ) q
        ORDER BY reporting_quarter DESC
    """)
    return [r["reporting_quarter"].isoformat() if r["reporting_quarter"] else None for r in rows]


@bp.route("/download")
def download():
    """Generate and return an Excel workbook using the same format as the import template.

    Query params:
        quarter: ISO date string (e.g. 2024-12-31) to filter quarterly tables.
                 Omit or pass 'all' to include every quarter.
    """
    quarter = request.args.get("quarter", "").strip()
    filter_quarter = quarter and quarter.lower() != "all"

    enum_values = _get_enum_values()

    # Fetch reference lists for dropdowns
    currency_codes = [r["currency_code"] for r in db.fetch_rows(
        "SELECT currency_code FROM redi.ref_currency ORDER BY currency_code")]
    country_codes = [r["country_code"] for r in db.fetch_rows(
        "SELECT country_code FROM redi.ref_country ORDER BY country_code")]
    subtypes = db.fetch_rows(
        "SELECT subtype_id, subtype_code FROM redi.ref_property_subtype ORDER BY parent_type, subtype_code")
    # Build subtype_id -> subtype_code map for export display
    subtype_id_to_code = {r["subtype_id"]: r["subtype_code"] for r in subtypes}

    wb = Workbook()
    wb.remove(wb.active)

    # -- Hidden lookup sheet for property subtypes --
    ws_lookup = wb.create_sheet(title="_Lookups")
    ws_lookup.append(["subtype_id", "subtype_code"])
    for row in subtypes:
        ws_lookup.append([row["subtype_id"], row["subtype_code"]])
    ws_lookup.sheet_state = "hidden"
    subtype_count = len(subtypes)
    subtype_formula = f"'_Lookups'!$B$2:$B${subtype_count + 1}" if subtype_count > 0 else None

    # -- Data sheets (same structure as import template) --
    for sheet_name, table_name, pk_col, columns in IMPORT_TABLES:
        # Build SELECT with only the template columns, cast enums to text
        select_cols = []
        for col in columns:
            enum_type = ENUM_COLUMNS.get((table_name, col))
            if enum_type:
                select_cols.append(f"{col}::text AS {col}")
            else:
                select_cols.append(col)
        select_str = ", ".join(select_cols)

        # Query with optional quarter filter
        if filter_quarter and table_name in _QUARTERLY_TABLES:
            sql = f"SELECT {select_str} FROM redi.{table_name} WHERE reporting_quarter = %s ORDER BY 1"
            rows = db.fetch_rows(sql, (quarter,))
        elif table_name in _QUARTERLY_TABLES:
            sql = f"SELECT {select_str} FROM redi.{table_name} ORDER BY reporting_quarter DESC, 1"
            rows = db.fetch_rows(sql)
        else:
            sql = f"SELECT {select_str} FROM redi.{table_name} ORDER BY 1"
            rows = db.fetch_rows(sql)

        # Create sheet with same headers as import template
        ws = wb.create_sheet(title=sheet_name)
        ws.append(columns)

        # Write data rows
        for row in rows:
            values = []
            for col in columns:
                v = row.get(col)
                if isinstance(v, datetime.timedelta):
                    v = str(v)
                # Convert property_subtype_id to human-readable code
                if col == "property_subtype_id" and v is not None and (table_name, col) in SUBTYPE_COLUMNS:
                    v = subtype_id_to_code.get(v, v)
                values.append(v)
            ws.append(values)

        _style_header(ws)

        # Add comments and dropdowns (identical to import template)
        for col_idx, col_name in enumerate(columns, start=1):
            comment_text = FIELD_COMMENTS.get((table_name, col_name))
            if comment_text:
                cell = ws.cell(row=1, column=col_idx)
                cell.comment = Comment(comment_text, "REDI Data Model 1.0")

            key = (table_name, col_name)

            enum_type = ENUM_COLUMNS.get(key)
            if enum_type and enum_type in enum_values:
                formula = '"' + ",".join(enum_values[enum_type]) + '"'
                _add_list_validation(ws, col_idx, formula)
            elif key in BOOLEAN_COLUMNS:
                _add_list_validation(ws, col_idx, '"TRUE,FALSE"',
                                     error_msg="Enter TRUE or FALSE.")
            elif key in CURRENCY_COLUMNS and currency_codes:
                formula = '"' + ",".join(currency_codes) + '"'
                _add_list_validation(ws, col_idx, formula,
                                     error_msg="Use a valid ISO 4217 currency code.")
            elif key in COUNTRY_COLUMNS and country_codes:
                formula = '"' + ",".join(country_codes) + '"'
                _add_list_validation(ws, col_idx, formula,
                                     error_msg="Use a valid ISO 3166 country code.")
            elif key in SUBTYPE_COLUMNS and subtype_formula:
                _add_list_validation(ws, col_idx, subtype_formula,
                                     error_msg="Use a valid property subtype. See 'Existing Records' tab.")

        _auto_width(ws)
        ws.freeze_panes = "A2"

    # -- Existing Records reference sheet --
    ws_ref = wb.create_sheet(title="Existing Records")
    ref_sections = [
        ("Funds", "SELECT fund_id, fund_name FROM redi.fund ORDER BY fund_name"),
        ("Assets", "SELECT asset_id, fund_id, asset_name FROM redi.asset ORDER BY asset_name"),
        ("Loan Investments", "SELECT loan_investment_id, fund_id, asset_name FROM redi.loan_investment ORDER BY asset_name"),
        ("Portfolio Assets", "SELECT portfolio_asset_id, parent_asset_id, fund_id, portfolio_asset_name FROM redi.portfolio_asset ORDER BY portfolio_asset_name"),
        ("Currencies", "SELECT currency_code, currency_name FROM redi.ref_currency ORDER BY currency_code"),
        ("Countries", "SELECT country_code, country_name FROM redi.ref_country ORDER BY country_code"),
        ("Property Subtypes", "SELECT subtype_id, parent_type::text, subtype_code, description FROM redi.ref_property_subtype ORDER BY parent_type, subtype_code"),
    ]

    current_row = 1
    for section_title, sql in ref_sections:
        ws_ref.cell(row=current_row, column=1, value=section_title).font = Font(
            bold=True, size=12, color="9A3412"
        )
        current_row += 1
        rows = db.fetch_rows(sql)
        if rows:
            headers = list(rows[0].keys())
            for ci, h in enumerate(headers, start=1):
                cell = ws_ref.cell(row=current_row, column=ci, value=h)
                cell.font = Font(bold=True, size=10)
            current_row += 1
            for row in rows:
                for ci, h in enumerate(headers, start=1):
                    v = row[h]
                    ws_ref.cell(row=current_row, column=ci, value=str(v) if v is not None else "")
                current_row += 1
        else:
            ws_ref.cell(row=current_row, column=1, value="(no records)").font = NOTE_FONT
            current_row += 1
        current_row += 1

    _auto_width(ws_ref)

    # Write to bytes
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    if filter_quarter:
        filename = f"REDI_Export_{quarter}.xlsx"
    else:
        filename = f"REDI_Export_All_{datetime.date.today().isoformat()}.xlsx"

    return send_file(
        buf,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=filename,
    )
