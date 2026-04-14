from flask import Blueprint
from api.crud import make_crud_routes

bp = Blueprint("portfolio_asset_quarterly", __name__, url_prefix="/api/portfolio-asset-quarterly")

VALID_COLUMNS = [
    "pa_quarterly_id", "portfolio_asset_id", "fund_id", "reporting_quarter",
    "is_new_asset", "effective_ownership_share", "nav", "gross_market_value",
    "lifecycle",
]

LIST_SQL = """
    SELECT paq.*,
        paq.lifecycle::text AS lifecycle,
        pa.portfolio_asset_name, f.fund_name
    FROM redi.portfolio_asset_quarterly paq
    JOIN redi.portfolio_asset pa ON pa.portfolio_asset_id = paq.portfolio_asset_id
    JOIN redi.fund f ON f.fund_id = paq.fund_id
    ORDER BY paq.reporting_quarter DESC, pa.portfolio_asset_name
"""

make_crud_routes(
    bp, "portfolio_asset_quarterly", "pa_quarterly_id", VALID_COLUMNS,
    list_sql=LIST_SQL,
    list_filters=[("fund_id", "paq.fund_id"), ("portfolio_asset_id", "paq.portfolio_asset_id"), ("quarter", "paq.reporting_quarter")],
)
