from flask import Blueprint
from api.crud import make_crud_routes

bp = Blueprint("asset_debt", __name__, url_prefix="/api/asset-debt")

VALID_COLUMNS = [
    "asset_debt_id", "asset_id", "fund_id", "reporting_quarter",
    "lender", "loan_type", "paydown_type", "loan_rate", "interest_rate",
    "origination_date", "maturity_date", "fully_extended_maturity",
    "derivative_maturity",
    "book_value", "market_value", "principal_payment",
    "interest_expense", "debt_service",
]

LIST_SQL = """
    SELECT d.*,
        d.loan_type::text AS loan_type,
        d.paydown_type::text AS paydown_type,
        a.asset_name, f.fund_name
    FROM redi.asset_debt d
    JOIN redi.asset a ON a.asset_id = d.asset_id
    JOIN redi.fund f ON f.fund_id = d.fund_id
    ORDER BY d.reporting_quarter DESC, a.asset_name
"""

make_crud_routes(
    bp, "asset_debt", "asset_debt_id", VALID_COLUMNS,
    list_sql=LIST_SQL,
    list_filters=[("fund_id", "d.fund_id"), ("asset_id", "d.asset_id"), ("quarter", "d.reporting_quarter")],
)
