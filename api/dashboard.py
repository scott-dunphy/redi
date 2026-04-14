from flask import Blueprint, jsonify
import db

bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@bp.route("")
def get_dashboard():
    row = db.fetch_one("""
        SELECT
            (SELECT COUNT(*) FROM redi.fund) AS fund_count,
            (SELECT COUNT(*) FROM redi.asset) AS asset_count,
            (SELECT COUNT(*) FROM redi.loan_investment) AS loan_count,
            (SELECT COUNT(*) FROM redi.portfolio_asset) AS portfolio_asset_count,
            (
                SELECT COALESCE(SUM(fund_nav), 0)
                FROM (
                    SELECT DISTINCT ON (fund_id) fund_id, fund_nav
                    FROM redi.fund_quarterly
                    ORDER BY fund_id, reporting_quarter DESC
                ) latest
            ) AS latest_nav_total,
            (
                SELECT MAX(reporting_quarter)
                FROM redi.fund_quarterly
            ) AS latest_quarter
    """)
    return jsonify(row)
