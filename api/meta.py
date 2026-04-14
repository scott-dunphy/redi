from flask import Blueprint, jsonify
import db

bp = Blueprint("meta", __name__, url_prefix="/api/meta")


@bp.route("/enums")
def get_enums():
    rows = db.fetch_enums()
    result = {}
    for row in rows:
        result[row["enum_name"]] = row["values"]
    return jsonify(result)


@bp.route("/schema/<table_name>")
def get_schema(table_name):
    allowed = {
        "fund", "fund_quarterly", "fund_level_debt", "asset", "asset_quarterly",
        "asset_debt", "loan_investment", "loan_investment_quarterly",
        "loan_investment_debt", "portfolio_asset", "portfolio_asset_quarterly",
        "fund_historical", "field_registry", "ref_currency", "ref_country",
        "ref_property_subtype",
    }
    if table_name not in allowed:
        return jsonify({"error": "Invalid table"}), 400
    cols = db.fetch_table_columns(table_name)
    return jsonify(cols)


@bp.route("/options")
def get_options():
    currencies = db.fetch_rows(
        "SELECT currency_code AS value, currency_name AS label FROM redi.ref_currency WHERE is_active = TRUE ORDER BY currency_code"
    )
    countries = db.fetch_rows(
        "SELECT country_code AS value, country_name AS label FROM redi.ref_country WHERE is_active = TRUE ORDER BY country_name"
    )
    property_subtypes = db.fetch_rows(
        "SELECT subtype_id::text AS value, subtype_code AS label, parent_type::text AS parent_type FROM redi.ref_property_subtype WHERE is_active = TRUE ORDER BY subtype_code"
    )
    funds = db.fetch_rows(
        "SELECT fund_id::text AS value, fund_name AS label FROM redi.fund ORDER BY fund_name"
    )
    assets = db.fetch_rows(
        "SELECT asset_id::text AS value, asset_name AS label, fund_id::text AS fund_id FROM redi.asset ORDER BY asset_name"
    )
    loan_investments = db.fetch_rows(
        "SELECT loan_investment_id::text AS value, asset_name AS label, fund_id::text AS fund_id FROM redi.loan_investment ORDER BY asset_name"
    )
    portfolio_assets_list = db.fetch_rows(
        "SELECT pa.portfolio_asset_id::text AS value, pa.portfolio_asset_name AS label, pa.parent_asset_id::text AS parent_asset_id, pa.fund_id::text AS fund_id "
        "FROM redi.portfolio_asset pa ORDER BY pa.portfolio_asset_name"
    )
    return jsonify({
        "currencies": currencies,
        "countries": countries,
        "property_subtypes": property_subtypes,
        "funds": funds,
        "assets": assets,
        "loan_investments": loan_investments,
        "portfolio_assets": portfolio_assets_list,
    })
