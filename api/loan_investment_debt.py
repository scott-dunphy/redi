from flask import Blueprint
from api.crud import make_crud_routes

bp = Blueprint("loan_investment_debt", __name__, url_prefix="/api/loan-investment-debt")

VALID_COLUMNS = [
    "loan_inv_debt_id", "loan_investment_id", "fund_id", "reporting_quarter",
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
        li.asset_name, f.fund_name
    FROM redi.loan_investment_debt d
    JOIN redi.loan_investment li ON li.loan_investment_id = d.loan_investment_id
    JOIN redi.fund f ON f.fund_id = d.fund_id
    ORDER BY d.reporting_quarter DESC, li.asset_name
"""

make_crud_routes(
    bp, "loan_investment_debt", "loan_inv_debt_id", VALID_COLUMNS,
    list_sql=LIST_SQL,
    list_filters=[("fund_id", "d.fund_id"), ("loan_investment_id", "d.loan_investment_id"), ("quarter", "d.reporting_quarter")],
)
