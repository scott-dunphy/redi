"""Generic CRUD helpers for building SQL from JSON payloads."""

from flask import request, jsonify
import db


# Maps (table_name, column_name) -> 'redi.enum_type' for enum casting
ENUM_COLUMNS = {
    # fund
    ("fund", "vehicle_structure"): "redi.vehicle_structure",
    ("fund", "investment_type"): "redi.investment_type",
    ("fund", "risk_profile"): "redi.risk_profile",
    ("fund", "region"): "redi.region",
    ("fund", "property_valuation_standard"): "redi.valuation_standard",
    ("fund", "accounting_standard"): "redi.accounting_standard",
    ("fund", "asset_twr_methodology"): "redi.twr_methodology",
    ("fund", "derivative_instruments"): "redi.derivative_usage",
    ("fund", "contribution_price_basis"): "redi.price_basis",
    ("fund", "contribution_policy_type"): "redi.policy_type",
    ("fund", "contribution_notification"): "redi.notification_period",
    ("fund", "redemption_price_basis"): "redi.price_basis",
    ("fund", "redemption_policy_type"): "redi.policy_type",
    ("fund", "redemption_realization_req"): "redi.notification_period",
    ("fund", "sfdr_categorization"): "redi.sfdr_category",
    ("fund", "esg_categorization"): "redi.esg_category",
    # fund_quarterly
    ("fund_quarterly", "contribution_queue_period"): "redi.queue_period",
    ("fund_quarterly", "redemption_queue_period"): "redi.queue_period",
    # asset
    ("asset", "ownership_type"): "redi.ownership_type",
    ("asset", "investment_structure"): "redi.investment_structure",
    ("asset", "property_type"): "redi.property_type",
    ("asset", "area_unit"): "redi.area_unit",
    ("asset", "other_area_unit"): "redi.other_area_unit",
    ("asset", "strategy_at_entry"): "redi.strategy_at_entry",
    # asset_quarterly
    ("asset_quarterly", "appraisal_type"): "redi.appraisal_type",
    ("asset_quarterly", "lifecycle"): "redi.lifecycle",
    # asset_debt
    ("asset_debt", "loan_type"): "redi.loan_rate_type",
    ("asset_debt", "paydown_type"): "redi.paydown_type",
    # fund_level_debt
    ("fund_level_debt", "facility_type"): "redi.fund_debt_facility_type",
    ("fund_level_debt", "loan_type"): "redi.loan_rate_type",
    ("fund_level_debt", "paydown_type"): "redi.paydown_type",
    # loan_investment
    ("loan_investment", "investment_structure"): "redi.investment_structure",
    ("loan_investment", "property_type"): "redi.property_type",
    # loan_investment_quarterly
    ("loan_investment_quarterly", "loan_lifecycle"): "redi.loan_lifecycle",
    ("loan_investment_quarterly", "event_of_default"): "redi.default_status",
    ("loan_investment_quarterly", "loan_type"): "redi.loan_rate_type",
    ("loan_investment_quarterly", "paydown_type"): "redi.paydown_type",
    # loan_investment_debt
    ("loan_investment_debt", "loan_type"): "redi.loan_rate_type",
    ("loan_investment_debt", "paydown_type"): "redi.paydown_type",
    # portfolio_asset
    ("portfolio_asset", "investment_structure"): "redi.investment_structure",
    ("portfolio_asset", "property_type"): "redi.property_type",
    ("portfolio_asset", "area_unit"): "redi.area_unit",
    ("portfolio_asset", "other_area_unit"): "redi.other_area_unit",
    # portfolio_asset_quarterly
    ("portfolio_asset_quarterly", "lifecycle"): "redi.lifecycle",
    # fund_historical (no enums)
}

# Columns that should never be set by the client
EXCLUDED_COLUMNS = {"created_at", "updated_at"}


def _col_placeholder(table_name, col):
    """Return the SQL placeholder for a column, with enum cast if needed."""
    enum_type = ENUM_COLUMNS.get((table_name, col))
    if enum_type:
        return f"%s::{enum_type}"
    return "%s"


def build_insert(table_name, pk_col, payload, valid_columns):
    """Build INSERT ... RETURNING pk SQL + params from a payload dict."""
    cols = []
    placeholders = []
    params = []
    for col in valid_columns:
        if col in payload and col != pk_col and col not in EXCLUDED_COLUMNS:
            val = payload[col]
            if val == "":
                val = None
            cols.append(col)
            placeholders.append(_col_placeholder(table_name, col))
            params.append(val)
    # Always set created_by
    cols.append("created_by")
    placeholders.append("%s")
    params.append("web-admin")

    sql = (
        f"INSERT INTO redi.{table_name} ({', '.join(cols)}) "
        f"VALUES ({', '.join(placeholders)}) "
        f"RETURNING {pk_col}"
    )
    return sql, params


def build_update(table_name, pk_col, pk_val, payload, valid_columns):
    """Build UPDATE ... SET ... WHERE pk = ... SQL + params."""
    sets = []
    params = []
    for col in valid_columns:
        if col in payload and col != pk_col and col not in EXCLUDED_COLUMNS:
            val = payload[col]
            if val == "":
                val = None
            sets.append(f"{col} = {_col_placeholder(table_name, col)}")
            params.append(val)
    sets.append("updated_at = NOW()")
    params.append(pk_val)
    sql = (
        f"UPDATE redi.{table_name} SET {', '.join(sets)} "
        f"WHERE {pk_col} = %s"
    )
    return sql, params


def make_crud_routes(bp, table_name, pk_col, valid_columns, list_sql=None, detail_sql=None, list_filters=None):
    """Register standard CRUD routes on a blueprint.

    list_sql: custom SELECT for listing (must use %s placeholders for any filters)
    detail_sql: custom SELECT for single record (must accept pk as %s)
    list_filters: list of (query_param, sql_column) tuples for WHERE filtering
    """

    @bp.route("", methods=["GET"])
    def list_records():
        if list_sql:
            where_clauses = []
            params = []
            if list_filters:
                for qp, sql_col in list_filters:
                    val = request.args.get(qp)
                    if val:
                        where_clauses.append(f"{sql_col} = %s")
                        params.append(val)
            if where_clauses:
                sql = list_sql + " WHERE " + " AND ".join(where_clauses)
            else:
                sql = list_sql
            rows = db.fetch_rows(sql, params if params else None)
        else:
            rows = db.fetch_rows(f"SELECT * FROM redi.{table_name} ORDER BY created_at DESC")
        return jsonify(rows)

    @bp.route("/<record_id>", methods=["GET"])
    def get_record(record_id):
        if detail_sql:
            row = db.fetch_one(detail_sql, (record_id,))
        else:
            row = db.fetch_one(
                f"SELECT * FROM redi.{table_name} WHERE {pk_col} = %s",
                (record_id,),
            )
        if not row:
            return jsonify({"error": "Not found"}), 404
        return jsonify(row)

    @bp.route("", methods=["POST"])
    def create_record():
        payload = request.get_json(force=True)
        sql, params = build_insert(table_name, pk_col, payload, valid_columns)
        result = db.execute(sql, params)
        return jsonify({"ok": True, "id": str(result[pk_col]) if result else None}), 201

    @bp.route("/<record_id>", methods=["PUT"])
    def update_record(record_id):
        payload = request.get_json(force=True)
        sql, params = build_update(table_name, pk_col, record_id, payload, valid_columns)
        db.execute(sql, params)
        return jsonify({"ok": True})

    @bp.route("/<record_id>", methods=["DELETE"])
    def delete_record(record_id):
        db.execute(
            f"DELETE FROM redi.{table_name} WHERE {pk_col} = %s",
            (record_id,),
        )
        return jsonify({"ok": True})
