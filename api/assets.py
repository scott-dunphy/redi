from flask import Blueprint
from api.crud import make_crud_routes

bp = Blueprint("assets", __name__, url_prefix="/api/assets")

VALID_COLUMNS = [
    "asset_id", "fund_id", "manager_asset_id", "asset_name",
    "is_portfolio_asset", "num_properties", "asset_description",
    "reporting_currency", "legal_ownership_share", "jv_partner",
    "ownership_type", "investment_structure", "property_type", "property_subtype_id",
    "street_address", "city", "zip_postal_code", "state_province", "country_code",
    "year_built", "last_renovated_year", "area_unit", "gross_area", "net_rentable_area",
    "num_units", "other_area_unit", "other_area", "clear_height", "cross_dock",
    "strategy_at_entry", "entry_date", "gross_purchase_price", "net_purchase_price",
    "initial_equity_balance", "exit_date", "gross_sales_price", "net_sales_price",
]

LIST_SQL = """
    SELECT
        a.asset_id, a.fund_id, f.fund_name, a.manager_asset_id, a.asset_name,
        a.ownership_type::text AS ownership_type,
        a.investment_structure::text AS investment_structure,
        a.property_type::text AS property_type,
        a.property_subtype_id, a.city, a.state_province, a.country_code,
        a.reporting_currency, a.entry_date,
        latest.reporting_quarter, latest.gross_market_value, latest.nav, latest.pct_leased
    FROM redi.asset a
    JOIN redi.fund f ON f.fund_id = a.fund_id
    LEFT JOIN LATERAL (
        SELECT reporting_quarter, gross_market_value, nav, pct_leased
        FROM redi.asset_quarterly aq
        WHERE aq.asset_id = a.asset_id
        ORDER BY reporting_quarter DESC
        LIMIT 1
    ) latest ON TRUE
    ORDER BY f.fund_name, a.asset_name
"""

DETAIL_SQL = """
    SELECT a.*,
        a.ownership_type::text AS ownership_type,
        a.investment_structure::text AS investment_structure,
        a.property_type::text AS property_type,
        a.area_unit::text AS area_unit,
        a.other_area_unit::text AS other_area_unit,
        a.strategy_at_entry::text AS strategy_at_entry
    FROM redi.asset a
    WHERE a.asset_id = %s
"""

make_crud_routes(
    bp, "asset", "asset_id", VALID_COLUMNS,
    list_sql=LIST_SQL, detail_sql=DETAIL_SQL,
    list_filters=[("fund_id", "a.fund_id")],
)
