from flask import Blueprint, jsonify, request
import db

bp = Blueprint("views", __name__, url_prefix="/api/views")

ALLOWED_VIEWS = {
    "fund-latest": "redi.v_fund_latest",
    "asset-detail": "redi.v_asset_detail",
    "fund-performance": "redi.v_fund_performance_ts",
    "debt-maturity": "redi.v_debt_maturity_schedule",
}


@bp.route("/<view_name>")
def get_view(view_name):
    table = ALLOWED_VIEWS.get(view_name)
    if not table:
        return jsonify({"error": "Unknown view"}), 404
    rows = db.fetch_rows(f"SELECT * FROM {table}")
    return jsonify(rows)
