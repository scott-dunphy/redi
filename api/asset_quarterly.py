from flask import Blueprint, request, jsonify
from api.crud import make_crud_routes
import db

bp = Blueprint("asset_quarterly", __name__, url_prefix="/api/asset-quarterly")

VALID_COLUMNS = [
    "asset_quarterly_id", "asset_id", "fund_id", "reporting_quarter", "is_new_asset",
    "effective_ownership_share", "committed_capital", "paid_in_capital",
    "total_distributions", "nav",
    "unlev_total_return_qtr", "unlev_total_return_si",
    "leveraged_gross_irr_si", "gross_tvpi_si",
    "gross_market_value", "gross_cost_basis", "capital_expenditures",
    "noi", "contract_rent_qtr", "market_rent_qtr",
    "appraisal_type", "appraisal_date",
    "contract_rent_next12", "market_rent_next12",
    "going_in_cap_rate", "discount_rate", "terminal_cap_rate",
    "stabilized_cap_rate", "rent_growth_3yr", "rent_growth_10yr",
    "net_initial_yield", "reversionary_potential",
    "lifecycle", "pct_leased", "lease_roll_next12",
    "wa_lease_term_yrs", "wa_lease_to_break_yrs",
    "projected_delivery_date", "projected_stabilized_date",
    "projected_gmv_at_stab", "projected_cost_at_stab",
    "projected_exit_date", "projected_gross_sales",
    "projected_gross_irr", "projected_gross_tvpi",
]

LIST_SQL = """
    SELECT aq.*,
        aq.appraisal_type::text AS appraisal_type,
        aq.lifecycle::text AS lifecycle,
        a.asset_name, f.fund_name
    FROM redi.asset_quarterly aq
    JOIN redi.asset a ON a.asset_id = aq.asset_id
    JOIN redi.fund f ON f.fund_id = aq.fund_id
    ORDER BY aq.reporting_quarter DESC, a.asset_name
"""

make_crud_routes(
    bp, "asset_quarterly", "asset_quarterly_id", VALID_COLUMNS,
    list_sql=LIST_SQL,
    list_filters=[("fund_id", "aq.fund_id"), ("asset_id", "aq.asset_id"), ("quarter", "aq.reporting_quarter")],
)


@bp.route("/copy", methods=["POST"])
def copy_quarter():
    payload = request.get_json(force=True)
    asset_id = payload["asset_id"]
    source_quarter = payload["source_quarter"]
    target_quarter = payload["target_quarter"]

    source = db.fetch_one(
        "SELECT * FROM redi.asset_quarterly WHERE asset_id = %s AND reporting_quarter = %s",
        (asset_id, source_quarter),
    )
    if not source:
        return jsonify({"error": "Source quarter not found"}), 404

    exclude = {"asset_quarterly_id", "reporting_quarter", "created_at", "updated_at", "created_by"}
    cols = [c for c in source.keys() if c not in exclude]
    placeholders = ["%s"] * len(cols)
    vals = [source[c] for c in cols]

    cols.extend(["reporting_quarter", "created_by"])
    placeholders.extend(["%s", "%s"])
    vals.extend([target_quarter, "web-admin"])

    sql = f"INSERT INTO redi.asset_quarterly ({', '.join(cols)}) VALUES ({', '.join(placeholders)}) RETURNING asset_quarterly_id"
    result = db.execute(sql, vals)
    return jsonify({"ok": True, "id": str(result["asset_quarterly_id"])}), 201
