from flask import Blueprint
from api.crud import make_crud_routes

bp = Blueprint("loan_investments", __name__, url_prefix="/api/loan-investments")

VALID_COLUMNS = [
    "loan_investment_id", "fund_id", "manager_asset_id", "asset_name",
    "reporting_currency", "investment_structure", "property_type", "property_subtype_id",
    "street_address", "city", "state_province", "zip_postal_code", "country_code",
]

LIST_SQL = """
    SELECT li.*,
        li.investment_structure::text AS investment_structure,
        li.property_type::text AS property_type,
        f.fund_name
    FROM redi.loan_investment li
    JOIN redi.fund f ON f.fund_id = li.fund_id
    ORDER BY f.fund_name, li.asset_name
"""

DETAIL_SQL = """
    SELECT li.*,
        li.investment_structure::text AS investment_structure,
        li.property_type::text AS property_type
    FROM redi.loan_investment li
    WHERE li.loan_investment_id = %s
"""

make_crud_routes(
    bp, "loan_investment", "loan_investment_id", VALID_COLUMNS,
    list_sql=LIST_SQL, detail_sql=DETAIL_SQL,
    list_filters=[("fund_id", "li.fund_id")],
)
