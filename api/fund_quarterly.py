from flask import Blueprint, request, jsonify
from api.crud import make_crud_routes
import db

bp = Blueprint("fund_quarterly", __name__, url_prefix="/api/fund-quarterly")

VALID_COLUMNS = [
    "fund_quarterly_id", "fund_id", "reporting_quarter", "reporting_currency",
    "num_investors", "num_shares_units", "committed_capital", "paid_in_capital",
    "unfunded_commitments", "total_distributions", "total_investments",
    "active_investments", "gresb_score",
    "fund_gav", "fund_nav", "nav_per_share", "inrev_nav",
    "issuance_trading_nav", "redemption_trading_nav",
    "re_investments_gmv", "re_investments_nav",
    "asset_debt_book_value", "asset_debt_market_value",
    "fund_debt_book_value", "fund_debt_market_value",
    "cash_equivalents", "other_assets", "other_liabilities",
    "derivatives_notional", "leverage_ltv_pct",
    "net_investment_income_bf", "mgmt_fees_accrued", "appreciation_bf",
    "re_appreciation_bf", "debt_appreciation_bf",
    "incentive_fees_accrued", "incentive_fees_paid",
    "accrued_incentive_bop", "accrued_incentive_eop",
    "distributed_income", "distributed_income_reinvested", "tax_expenses",
    "weighted_avg_equity",
    "gross_twr_total", "gross_twr_total_prefx", "gross_twr_income",
    "gross_twr_income_prefx", "gross_twr_appr", "gross_twr_appr_prefx",
    "gross_twr_appr_re", "gross_twr_appr_debt",
    "net_twr_total", "net_twr_total_prefx", "net_twr_income",
    "net_twr_income_prefx", "net_twr_appr", "net_twr_appr_prefx",
    "unlev_prop_total_return", "unlev_prop_income_return", "unlev_prop_appr_return",
    "gross_irr_si", "net_irr_si",
    "gross_tvpi_si", "net_tvpi_si", "pic_si", "dpi_si", "rvpi_si",
    "pct_leased_all", "pct_leased_operating",
    "wa_cost_of_debt", "wa_years_to_maturity",
    "new_commitments", "cancelled_commitments", "capital_contributions",
    "contribution_queue", "contribution_queue_period", "contribution_gate",
    "new_redemption_requests", "cancelled_redemptions", "redemptions_paid",
    "redemption_queue", "redemption_queue_period", "redemption_gate",
    "secondary_market_trades",
    "projected_gross_irr", "projected_net_irr",
    "projected_net_tvpi", "projected_gross_tvpi",
]

LIST_SQL = """
    SELECT fq.*,
        fq.contribution_queue_period::text AS contribution_queue_period,
        fq.redemption_queue_period::text AS redemption_queue_period,
        f.fund_name
    FROM redi.fund_quarterly fq
    JOIN redi.fund f ON f.fund_id = fq.fund_id
    ORDER BY fq.reporting_quarter DESC, f.fund_name
"""

make_crud_routes(
    bp, "fund_quarterly", "fund_quarterly_id", VALID_COLUMNS,
    list_sql=LIST_SQL,
    list_filters=[("fund_id", "fq.fund_id"), ("quarter", "fq.reporting_quarter")],
)


@bp.route("/copy", methods=["POST"])
def copy_quarter():
    payload = request.get_json(force=True)
    fund_id = payload["fund_id"]
    source_quarter = payload["source_quarter"]
    target_quarter = payload["target_quarter"]

    source = db.fetch_one(
        "SELECT * FROM redi.fund_quarterly WHERE fund_id = %s AND reporting_quarter = %s",
        (fund_id, source_quarter),
    )
    if not source:
        return jsonify({"error": "Source quarter not found"}), 404

    exclude = {"fund_quarterly_id", "reporting_quarter", "created_at", "updated_at", "created_by"}
    cols = [c for c in source.keys() if c not in exclude]
    placeholders = ["%s"] * len(cols)
    vals = [source[c] for c in cols]

    cols.extend(["reporting_quarter", "created_by"])
    placeholders.extend(["%s", "%s"])
    vals.extend([target_quarter, "web-admin"])

    sql = f"INSERT INTO redi.fund_quarterly ({', '.join(cols)}) VALUES ({', '.join(placeholders)}) RETURNING fund_quarterly_id"
    result = db.execute(sql, vals)
    return jsonify({"ok": True, "id": str(result["fund_quarterly_id"])}), 201
