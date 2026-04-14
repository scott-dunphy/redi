from flask import Blueprint, request, jsonify
import db

bp = Blueprint("field_registry", __name__, url_prefix="/api/field-registry")


@bp.route("", methods=["GET"])
def list_fields():
    domain = request.args.get("domain")
    if domain:
        rows = db.fetch_rows(
            "SELECT * FROM redi.field_registry WHERE redi_domain = %s ORDER BY redi_field_code",
            (domain,),
        )
    else:
        rows = db.fetch_rows("SELECT * FROM redi.field_registry ORDER BY redi_field_code")
    return jsonify(rows)


@bp.route("/<int:uid>", methods=["GET"])
def get_field(uid):
    row = db.fetch_one("SELECT * FROM redi.field_registry WHERE redi_field_uid = %s", (uid,))
    if not row:
        return jsonify({"error": "Not found"}), 404
    return jsonify(row)


@bp.route("", methods=["POST"])
def create_field():
    p = request.get_json(force=True)
    db.execute(
        """INSERT INTO redi.field_registry
        (redi_field_uid, redi_field_code, redi_field_name, redi_field_description,
         redi_field_type, redi_domain, redi_sub_domain, redi_data_type,
         list_id, usage_notes, ncreif_reference, inrev_reference,
         db_table, db_column,
         scope_oef_na, scope_oef_apac, scope_oef_eu, scope_sma_global, scope_cef_global)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        (
            p.get("redi_field_uid"), p.get("redi_field_code"), p.get("redi_field_name"),
            p.get("redi_field_description"), p.get("redi_field_type"),
            p.get("redi_domain"), p.get("redi_sub_domain"), p.get("redi_data_type"),
            p.get("list_id"), p.get("usage_notes"),
            p.get("ncreif_reference"), p.get("inrev_reference"),
            p.get("db_table"), p.get("db_column"),
            p.get("scope_oef_na", False), p.get("scope_oef_apac", False),
            p.get("scope_oef_eu", False), p.get("scope_sma_global", False),
            p.get("scope_cef_global", False),
        ),
    )
    return jsonify({"ok": True}), 201


@bp.route("/<int:uid>", methods=["PUT"])
def update_field(uid):
    p = request.get_json(force=True)
    db.execute(
        """UPDATE redi.field_registry SET
            redi_field_code=%s, redi_field_name=%s, redi_field_description=%s,
            redi_field_type=%s, redi_domain=%s, redi_sub_domain=%s, redi_data_type=%s,
            list_id=%s, usage_notes=%s, ncreif_reference=%s, inrev_reference=%s,
            db_table=%s, db_column=%s,
            scope_oef_na=%s, scope_oef_apac=%s, scope_oef_eu=%s, scope_sma_global=%s, scope_cef_global=%s
        WHERE redi_field_uid=%s""",
        (
            p.get("redi_field_code"), p.get("redi_field_name"),
            p.get("redi_field_description"), p.get("redi_field_type"),
            p.get("redi_domain"), p.get("redi_sub_domain"), p.get("redi_data_type"),
            p.get("list_id"), p.get("usage_notes"),
            p.get("ncreif_reference"), p.get("inrev_reference"),
            p.get("db_table"), p.get("db_column"),
            p.get("scope_oef_na", False), p.get("scope_oef_apac", False),
            p.get("scope_oef_eu", False), p.get("scope_sma_global", False),
            p.get("scope_cef_global", False),
            uid,
        ),
    )
    return jsonify({"ok": True})


@bp.route("/<int:uid>", methods=["DELETE"])
def delete_field(uid):
    db.execute("DELETE FROM redi.field_registry WHERE redi_field_uid=%s", (uid,))
    return jsonify({"ok": True})
