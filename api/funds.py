from flask import Blueprint
from api.crud import make_crud_routes

bp = Blueprint("funds", __name__, url_prefix="/api/funds")

VALID_COLUMNS = [
    "fund_id", "fund_name", "fund_sponsor", "portfolio_manager", "deputy_pm",
    "contact_name", "contact_email", "dedicated_professionals", "investment_strategy",
    "vehicle_structure", "investment_type", "risk_profile", "region",
    "fund_jurisdiction", "reporting_currency",
    "valuation_policy_desc", "property_valuation_standard", "third_party_val_reviewer",
    "accounting_standard", "fund_benchmark", "asset_twr_methodology",
    "fund_leverage_limit", "deal_leverage_limit", "derivative_instruments",
    "inrev_sdds_submitted",
    "vintage_year", "initial_closing_date", "final_closing_date",
    "investment_period_start", "investment_period_end", "max_extendable_term_end",
    "target_fund_size", "target_gross_twr", "target_net_twr",
    "target_gross_irr", "target_net_irr", "target_distributed_income",
    "target_pct_non_income", "target_leverage",
    "mgmt_fee_formula", "incentive_fee_formula",
    "contribution_price_basis", "contribution_policy_type", "contribution_notification",
    "redemption_price_basis", "redemption_policy_type", "redemption_notification_days",
    "redemption_realization_req", "redemption_process_desc",
    "redemption_policy_limits", "fund_redemption_amt_limits", "investor_redemption_limits",
    "gresb_reporting", "sfdr_categorization", "esg_categorization", "inrev_esg_sdds_submitted",
]

LIST_SQL = """
    SELECT
        f.fund_id, f.fund_name, f.fund_sponsor, f.portfolio_manager,
        f.contact_name, f.contact_email,
        f.vehicle_structure::text AS vehicle_structure,
        f.investment_type::text AS investment_type,
        f.risk_profile::text AS risk_profile,
        f.region::text AS region,
        f.reporting_currency,
        latest.reporting_quarter,
        latest.fund_nav,
        latest.active_investments
    FROM redi.fund f
    LEFT JOIN LATERAL (
        SELECT reporting_quarter, fund_nav, active_investments
        FROM redi.fund_quarterly fq
        WHERE fq.fund_id = f.fund_id
        ORDER BY reporting_quarter DESC
        LIMIT 1
    ) latest ON TRUE
    ORDER BY f.fund_name
"""

DETAIL_SQL = """
    SELECT f.*,
        f.vehicle_structure::text AS vehicle_structure,
        f.investment_type::text AS investment_type,
        f.risk_profile::text AS risk_profile,
        f.region::text AS region,
        f.property_valuation_standard::text AS property_valuation_standard,
        f.accounting_standard::text AS accounting_standard,
        f.asset_twr_methodology::text AS asset_twr_methodology,
        f.derivative_instruments::text AS derivative_instruments,
        f.contribution_price_basis::text AS contribution_price_basis,
        f.contribution_policy_type::text AS contribution_policy_type,
        f.contribution_notification::text AS contribution_notification,
        f.redemption_price_basis::text AS redemption_price_basis,
        f.redemption_policy_type::text AS redemption_policy_type,
        f.redemption_realization_req::text AS redemption_realization_req,
        f.sfdr_categorization::text AS sfdr_categorization,
        f.esg_categorization::text AS esg_categorization
    FROM redi.fund f
    WHERE f.fund_id = %s
"""

make_crud_routes(bp, "fund", "fund_id", VALID_COLUMNS, list_sql=LIST_SQL, detail_sql=DETAIL_SQL)
