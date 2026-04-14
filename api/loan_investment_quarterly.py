from flask import Blueprint, request, jsonify
from api.crud import make_crud_routes
import db

bp = Blueprint("loan_investment_quarterly", __name__, url_prefix="/api/loan-investment-quarterly")

VALID_COLUMNS = [
    "loan_inv_quarterly_id", "loan_investment_id", "fund_id", "reporting_quarter",
    "is_new_asset",
    "effective_ownership_share", "committed_capital", "paid_in_capital",
    "total_distributions", "nav",
    "unlev_total_return_qtr", "unlev_total_return_si",
    "leveraged_gross_irr_si", "gross_tvpi_si",
    "loan_lifecycle", "event_of_default",
    "loan_type", "paydown_type", "loan_rate", "interest_rate",
    "origination_date", "maturity_date", "fully_extended_maturity",
    "book_value", "market_value", "principal_receipt", "interest_income",
    "debt_service_received", "first_dollar_ltv", "last_dollar_ltv",
    "projected_gross_irr", "projected_gross_tvpi",
    "collateral_gmv", "collateral_noi", "collateral_pct_leased",
]

LIST_SQL = """
    SELECT liq.*,
        liq.loan_lifecycle::text AS loan_lifecycle,
        liq.event_of_default::text AS event_of_default,
        liq.loan_type::text AS loan_type,
        liq.paydown_type::text AS paydown_type,
        li.asset_name, f.fund_name
    FROM redi.loan_investment_quarterly liq
    JOIN redi.loan_investment li ON li.loan_investment_id = liq.loan_investment_id
    JOIN redi.fund f ON f.fund_id = liq.fund_id
    ORDER BY liq.reporting_quarter DESC, li.asset_name
"""

make_crud_routes(
    bp, "loan_investment_quarterly", "loan_inv_quarterly_id", VALID_COLUMNS,
    list_sql=LIST_SQL,
    list_filters=[("fund_id", "liq.fund_id"), ("loan_investment_id", "liq.loan_investment_id"), ("quarter", "liq.reporting_quarter")],
)


@bp.route("/copy", methods=["POST"])
def copy_quarter():
    payload = request.get_json(force=True)
    loan_investment_id = payload["loan_investment_id"]
    source_quarter = payload["source_quarter"]
    target_quarter = payload["target_quarter"]

    source = db.fetch_one(
        "SELECT * FROM redi.loan_investment_quarterly WHERE loan_investment_id = %s AND reporting_quarter = %s",
        (loan_investment_id, source_quarter),
    )
    if not source:
        return jsonify({"error": "Source quarter not found"}), 404

    exclude = {"loan_inv_quarterly_id", "reporting_quarter", "created_at", "updated_at", "created_by"}
    cols = [c for c in source.keys() if c not in exclude]
    placeholders = ["%s"] * len(cols)
    vals = [source[c] for c in cols]

    cols.extend(["reporting_quarter", "created_by"])
    placeholders.extend(["%s", "%s"])
    vals.extend([target_quarter, "web-admin"])

    sql = f"INSERT INTO redi.loan_investment_quarterly ({', '.join(cols)}) VALUES ({', '.join(placeholders)}) RETURNING loan_inv_quarterly_id"
    result = db.execute(sql, vals)
    return jsonify({"ok": True, "id": str(result["loan_inv_quarterly_id"])}), 201
