from flask import Blueprint
from api.crud import make_crud_routes

bp = Blueprint("fund_historical", __name__, url_prefix="/api/fund-historical")

VALID_COLUMNS = [
    "fund_historical_id", "fund_id", "reporting_quarter",
    "fund_gav", "fund_nav", "re_investments_gmv", "re_investments_nav",
    "leverage_ltv_pct",
    "net_investment_income_bf", "mgmt_fees_accrued", "appreciation_bf",
    "debt_appreciation_bf", "re_appreciation_bf",
    "incentive_fees_accrued", "distributed_income",
    "weighted_avg_equity",
    "gross_twr_total", "gross_twr_total_prefx", "gross_twr_income",
    "gross_twr_income_prefx", "gross_twr_appr", "gross_twr_appr_prefx",
    "gross_twr_appr_re", "gross_twr_appr_debt",
    "net_twr_total", "net_twr_total_prefx", "net_twr_income",
    "net_twr_income_prefx", "net_twr_appr", "net_twr_appr_prefx",
    "going_in_cap_rate", "discount_rate", "terminal_cap_rate",
    "stabilized_cap_rate", "net_initial_yield", "reversionary_potential",
    "pct_leased_all", "pct_leased_operating",
    "contribution_queue", "redemption_queue",
]

LIST_SQL = """
    SELECT fh.*, f.fund_name
    FROM redi.fund_historical fh
    JOIN redi.fund f ON f.fund_id = fh.fund_id
    ORDER BY fh.reporting_quarter DESC, f.fund_name
"""

make_crud_routes(
    bp, "fund_historical", "fund_historical_id", VALID_COLUMNS,
    list_sql=LIST_SQL,
    list_filters=[("fund_id", "fh.fund_id"), ("quarter", "fh.reporting_quarter")],
)
