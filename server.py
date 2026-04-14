#!/usr/bin/env python3

import json
import os
import subprocess
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


ROOT = Path(__file__).resolve().parent
STATIC_DIR = ROOT / "web"
HOST = os.environ.get("REDI_WEB_HOST", "127.0.0.1")
PORT = int(os.environ.get("REDI_WEB_PORT", "8000"))
DB_NAME = os.environ.get("PGDATABASE", "redi")
DB_USER = os.environ.get("PGUSER", os.environ.get("USER", "scottdunphy"))
PSQL_BIN = os.environ.get("PSQL_BIN", "/opt/homebrew/opt/postgresql@18/bin/psql")


def sql_literal(value):
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return str(value)
    escaped = str(value).replace("'", "''")
    return f"'{escaped}'"


def json_sql(query):
    return (
        "SELECT COALESCE(json_agg(row_to_json(t)), '[]'::json)::text "
        f"FROM ({query}) AS t;"
    )


def run_sql(query):
    command = [
        PSQL_BIN,
        "-X",
        "-U",
        DB_USER,
        "-d",
        DB_NAME,
        "-Atqc",
        query,
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "psql query failed")
    return result.stdout.strip()


def fetch_rows(query):
    raw = run_sql(json_sql(query))
    if not raw:
        return []
    return json.loads(raw)


def execute(query):
    return run_sql(query)


def fetch_dashboard():
    return fetch_rows(
        """
        SELECT
            (SELECT COUNT(*) FROM redi.fund) AS fund_count,
            (SELECT COUNT(*) FROM redi.asset) AS asset_count,
            (SELECT COUNT(*) FROM redi.loan_investment) AS loan_count,
            (
                SELECT COALESCE(SUM(fund_nav), 0)
                FROM (
                    SELECT DISTINCT ON (fund_id) fund_id, fund_nav
                    FROM redi.fund_quarterly
                    ORDER BY fund_id, reporting_quarter DESC
                ) latest
            ) AS latest_nav_total
        """
    )[0]


def fetch_funds():
    return fetch_rows(
        """
        SELECT
            f.fund_id,
            f.fund_name,
            f.fund_sponsor,
            f.contact_name,
            f.contact_email,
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
    )


def fetch_assets(fund_id=None):
    where_clause = ""
    if fund_id:
        where_clause = f"WHERE a.fund_id = {sql_literal(fund_id)}"
    return fetch_rows(
        f"""
        SELECT
            a.asset_id,
            a.fund_id,
            f.fund_name,
            a.manager_asset_id,
            a.asset_name,
            a.ownership_type::text AS ownership_type,
            a.investment_structure::text AS investment_structure,
            a.property_type::text AS property_type,
            a.property_subtype_id,
            a.city,
            a.state_province,
            a.country_code,
            a.reporting_currency,
            a.entry_date,
            latest.reporting_quarter,
            latest.gross_market_value,
            latest.nav,
            latest.pct_leased
        FROM redi.asset a
        JOIN redi.fund f ON f.fund_id = a.fund_id
        LEFT JOIN LATERAL (
            SELECT reporting_quarter, gross_market_value, nav, pct_leased
            FROM redi.asset_quarterly aq
            WHERE aq.asset_id = a.asset_id
            ORDER BY reporting_quarter DESC
            LIMIT 1
        ) latest ON TRUE
        {where_clause}
        ORDER BY f.fund_name, a.asset_name
        """
    )


def fetch_select_options():
    return {
        "currencies": fetch_rows(
            "SELECT currency_code AS value, currency_name AS label FROM redi.ref_currency ORDER BY currency_code"
        ),
        "countries": fetch_rows(
            "SELECT country_code AS value, country_name AS label FROM redi.ref_country ORDER BY country_name"
        ),
        "property_subtypes": fetch_rows(
            """
            SELECT subtype_id::text AS value, subtype_code AS label
            FROM redi.ref_property_subtype
            ORDER BY subtype_code
            """
        ),
    }


def insert_fund(payload):
    execute(
        f"""
        INSERT INTO redi.fund (
            fund_name,
            fund_sponsor,
            contact_name,
            contact_email,
            vehicle_structure,
            investment_type,
            risk_profile,
            region,
            reporting_currency,
            created_by
        ) VALUES (
            {sql_literal(payload.get('fund_name'))},
            {sql_literal(payload.get('fund_sponsor'))},
            {sql_literal(payload.get('contact_name'))},
            {sql_literal(payload.get('contact_email'))},
            {sql_literal(payload.get('vehicle_structure'))}::redi.vehicle_structure,
            {sql_literal(payload.get('investment_type'))}::redi.investment_type,
            {sql_literal(payload.get('risk_profile'))}::redi.risk_profile,
            {sql_literal(payload.get('region'))}::redi.region,
            {sql_literal(payload.get('reporting_currency'))},
            'web-admin'
        )
        """
    )


def update_fund(fund_id, payload):
    execute(
        f"""
        UPDATE redi.fund
        SET
            fund_name = {sql_literal(payload.get('fund_name'))},
            fund_sponsor = {sql_literal(payload.get('fund_sponsor'))},
            contact_name = {sql_literal(payload.get('contact_name'))},
            contact_email = {sql_literal(payload.get('contact_email'))},
            vehicle_structure = {sql_literal(payload.get('vehicle_structure'))}::redi.vehicle_structure,
            investment_type = {sql_literal(payload.get('investment_type'))}::redi.investment_type,
            risk_profile = {sql_literal(payload.get('risk_profile'))}::redi.risk_profile,
            region = {sql_literal(payload.get('region'))}::redi.region,
            reporting_currency = {sql_literal(payload.get('reporting_currency'))},
            updated_at = NOW(),
            created_by = 'web-admin'
        WHERE fund_id = {sql_literal(fund_id)}
        """
    )


def insert_asset(payload):
    execute(
        f"""
        INSERT INTO redi.asset (
            fund_id,
            manager_asset_id,
            asset_name,
            reporting_currency,
            ownership_type,
            investment_structure,
            property_type,
            property_subtype_id,
            city,
            state_province,
            country_code,
            entry_date,
            created_by
        ) VALUES (
            {sql_literal(payload.get('fund_id'))},
            {sql_literal(payload.get('manager_asset_id'))},
            {sql_literal(payload.get('asset_name'))},
            {sql_literal(payload.get('reporting_currency'))},
            {sql_literal(payload.get('ownership_type'))}::redi.ownership_type,
            {sql_literal(payload.get('investment_structure'))}::redi.investment_structure,
            {sql_literal(payload.get('property_type'))}::redi.property_type,
            {sql_literal(payload.get('property_subtype_id'))},
            {sql_literal(payload.get('city'))},
            {sql_literal(payload.get('state_province'))},
            {sql_literal(payload.get('country_code'))},
            {sql_literal(payload.get('entry_date'))},
            'web-admin'
        )
        """
    )


def update_asset(asset_id, payload):
    execute(
        f"""
        UPDATE redi.asset
        SET
            fund_id = {sql_literal(payload.get('fund_id'))},
            manager_asset_id = {sql_literal(payload.get('manager_asset_id'))},
            asset_name = {sql_literal(payload.get('asset_name'))},
            reporting_currency = {sql_literal(payload.get('reporting_currency'))},
            ownership_type = {sql_literal(payload.get('ownership_type'))}::redi.ownership_type,
            investment_structure = {sql_literal(payload.get('investment_structure'))}::redi.investment_structure,
            property_type = {sql_literal(payload.get('property_type'))}::redi.property_type,
            property_subtype_id = {sql_literal(payload.get('property_subtype_id'))},
            city = {sql_literal(payload.get('city'))},
            state_province = {sql_literal(payload.get('state_province'))},
            country_code = {sql_literal(payload.get('country_code'))},
            entry_date = {sql_literal(payload.get('entry_date'))},
            updated_at = NOW(),
            created_by = 'web-admin'
        WHERE asset_id = {sql_literal(asset_id)}
        """
    )


class Handler(BaseHTTPRequestHandler):
    def respond_json(self, payload, status=HTTPStatus.OK):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def respond_file(self, file_path):
        data = file_path.read_bytes()
        content_type = "text/html; charset=utf-8"
        if file_path.suffix == ".js":
            content_type = "application/javascript; charset=utf-8"
        elif file_path.suffix == ".css":
            content_type = "text/css; charset=utf-8"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def parse_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length) if length else b"{}"
        return json.loads(body.decode("utf-8"))

    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/":
                return self.respond_file(STATIC_DIR / "index.html")
            if parsed.path.startswith("/static/"):
                return self.respond_file(STATIC_DIR / parsed.path.removeprefix("/static/"))
            if parsed.path == "/api/health":
                return self.respond_json({"ok": True, "database": DB_NAME, "user": DB_USER})
            if parsed.path == "/api/dashboard":
                return self.respond_json(fetch_dashboard())
            if parsed.path == "/api/funds":
                return self.respond_json(fetch_funds())
            if parsed.path == "/api/assets":
                query = parse_qs(parsed.query)
                fund_id = query.get("fund_id", [None])[0]
                return self.respond_json(fetch_assets(fund_id))
            if parsed.path == "/api/options":
                return self.respond_json(fetch_select_options())
            return self.respond_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)
        except Exception as exc:
            return self.respond_json({"error": str(exc)}, status=HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_POST(self):
        parsed = urlparse(self.path)
        try:
            payload = self.parse_json()
            if parsed.path == "/api/funds":
                insert_fund(payload)
                return self.respond_json({"ok": True}, status=HTTPStatus.CREATED)
            if parsed.path == "/api/assets":
                insert_asset(payload)
                return self.respond_json({"ok": True}, status=HTTPStatus.CREATED)
            return self.respond_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)
        except Exception as exc:
            return self.respond_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)

    def do_PUT(self):
        parsed = urlparse(self.path)
        try:
            payload = self.parse_json()
            if parsed.path.startswith("/api/funds/"):
                fund_id = parsed.path.rsplit("/", 1)[-1]
                update_fund(fund_id, payload)
                return self.respond_json({"ok": True})
            if parsed.path.startswith("/api/assets/"):
                asset_id = parsed.path.rsplit("/", 1)[-1]
                update_asset(asset_id, payload)
                return self.respond_json({"ok": True})
            return self.respond_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)
        except Exception as exc:
            return self.respond_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)


if __name__ == "__main__":
    httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"REDI web admin running at http://{HOST}:{PORT}")
    httpd.serve_forever()
