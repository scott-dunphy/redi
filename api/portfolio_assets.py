from flask import Blueprint
from api.crud import make_crud_routes

bp = Blueprint("portfolio_assets", __name__, url_prefix="/api/portfolio-assets")

VALID_COLUMNS = [
    "portfolio_asset_id", "parent_asset_id", "fund_id",
    "manager_portfolio_asset_id", "portfolio_asset_name",
    "reporting_currency", "investment_structure", "property_type", "property_subtype_id",
    "street_address", "city", "zip_postal_code", "state_province", "country_code",
    "area_unit", "gross_area", "num_units", "other_area_unit", "other_area",
    "entry_date", "gross_purchase_price", "exit_date", "gross_sales_price",
]

LIST_SQL = """
    SELECT pa.*,
        pa.investment_structure::text AS investment_structure,
        pa.property_type::text AS property_type,
        pa.area_unit::text AS area_unit,
        pa.other_area_unit::text AS other_area_unit,
        a.asset_name AS parent_asset_name,
        f.fund_name
    FROM redi.portfolio_asset pa
    JOIN redi.asset a ON a.asset_id = pa.parent_asset_id
    JOIN redi.fund f ON f.fund_id = pa.fund_id
    ORDER BY f.fund_name, a.asset_name, pa.portfolio_asset_name
"""

DETAIL_SQL = """
    SELECT pa.*,
        pa.investment_structure::text AS investment_structure,
        pa.property_type::text AS property_type,
        pa.area_unit::text AS area_unit,
        pa.other_area_unit::text AS other_area_unit
    FROM redi.portfolio_asset pa
    WHERE pa.portfolio_asset_id = %s
"""

make_crud_routes(
    bp, "portfolio_asset", "portfolio_asset_id", VALID_COLUMNS,
    list_sql=LIST_SQL, detail_sql=DETAIL_SQL,
    list_filters=[("fund_id", "pa.fund_id"), ("parent_asset_id", "pa.parent_asset_id")],
)
