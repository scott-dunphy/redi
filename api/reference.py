from flask import Blueprint, request, jsonify
import db

bp = Blueprint("reference", __name__, url_prefix="/api/reference")


# --- Currencies ---
@bp.route("/currencies", methods=["GET"])
def list_currencies():
    return jsonify(db.fetch_rows("SELECT * FROM redi.ref_currency ORDER BY currency_code"))

@bp.route("/currencies", methods=["POST"])
def create_currency():
    p = request.get_json(force=True)
    db.execute(
        "INSERT INTO redi.ref_currency (currency_code, currency_name, numeric_code, is_active) VALUES (%s, %s, %s, %s)",
        (p.get("currency_code"), p.get("currency_name"), p.get("numeric_code") or None, p.get("is_active", True)),
    )
    return jsonify({"ok": True}), 201

@bp.route("/currencies/<code>", methods=["PUT"])
def update_currency(code):
    p = request.get_json(force=True)
    db.execute(
        "UPDATE redi.ref_currency SET currency_name=%s, numeric_code=%s, is_active=%s WHERE currency_code=%s",
        (p.get("currency_name"), p.get("numeric_code") or None, p.get("is_active", True), code),
    )
    return jsonify({"ok": True})

@bp.route("/currencies/<code>", methods=["DELETE"])
def delete_currency(code):
    db.execute("DELETE FROM redi.ref_currency WHERE currency_code=%s", (code,))
    return jsonify({"ok": True})


# --- Countries ---
@bp.route("/countries", methods=["GET"])
def list_countries():
    return jsonify(db.fetch_rows("SELECT * FROM redi.ref_country ORDER BY country_name"))

@bp.route("/countries", methods=["POST"])
def create_country():
    p = request.get_json(force=True)
    db.execute(
        "INSERT INTO redi.ref_country (country_code, country_name, alpha_3, numeric_code, is_active) VALUES (%s, %s, %s, %s, %s)",
        (p.get("country_code"), p.get("country_name"), p.get("alpha_3") or None, p.get("numeric_code") or None, p.get("is_active", True)),
    )
    return jsonify({"ok": True}), 201

@bp.route("/countries/<code>", methods=["PUT"])
def update_country(code):
    p = request.get_json(force=True)
    db.execute(
        "UPDATE redi.ref_country SET country_name=%s, alpha_3=%s, numeric_code=%s, is_active=%s WHERE country_code=%s",
        (p.get("country_name"), p.get("alpha_3") or None, p.get("numeric_code") or None, p.get("is_active", True), code),
    )
    return jsonify({"ok": True})

@bp.route("/countries/<code>", methods=["DELETE"])
def delete_country(code):
    db.execute("DELETE FROM redi.ref_country WHERE country_code=%s", (code,))
    return jsonify({"ok": True})


# --- Property Subtypes ---
@bp.route("/property-subtypes", methods=["GET"])
def list_property_subtypes():
    return jsonify(db.fetch_rows(
        "SELECT subtype_id, parent_type::text AS parent_type, subtype_code, description, is_active "
        "FROM redi.ref_property_subtype ORDER BY subtype_code"
    ))

@bp.route("/property-subtypes", methods=["POST"])
def create_property_subtype():
    p = request.get_json(force=True)
    db.execute(
        "INSERT INTO redi.ref_property_subtype (parent_type, subtype_code, description, is_active) VALUES (%s::redi.property_type, %s, %s, %s)",
        (p.get("parent_type"), p.get("subtype_code"), p.get("description") or None, p.get("is_active", True)),
    )
    return jsonify({"ok": True}), 201

@bp.route("/property-subtypes/<int:subtype_id>", methods=["PUT"])
def update_property_subtype(subtype_id):
    p = request.get_json(force=True)
    db.execute(
        "UPDATE redi.ref_property_subtype SET parent_type=%s::redi.property_type, subtype_code=%s, description=%s, is_active=%s WHERE subtype_id=%s",
        (p.get("parent_type"), p.get("subtype_code"), p.get("description") or None, p.get("is_active", True), subtype_id),
    )
    return jsonify({"ok": True})

@bp.route("/property-subtypes/<int:subtype_id>", methods=["DELETE"])
def delete_property_subtype(subtype_id):
    db.execute("DELETE FROM redi.ref_property_subtype WHERE subtype_id=%s", (subtype_id,))
    return jsonify({"ok": True})
