#!/usr/bin/env python3
"""REDI Web Application - Flask backend with full CRUD for all database tables."""

import json
import decimal
import datetime
from pathlib import Path

from flask import Flask, send_from_directory, jsonify

import db
from config import WEB_HOST, WEB_PORT
from api import all_blueprints

ROOT = Path(__file__).resolve().parent
STATIC_DIR = ROOT / "web"


class REDIEncoder(json.JSONEncoder):
    def default(self, o):
        if isinstance(o, decimal.Decimal):
            return float(o)
        if isinstance(o, (datetime.date, datetime.datetime)):
            return o.isoformat()
        if isinstance(o, datetime.timedelta):
            return str(o)
        return super().default(o)


app = Flask(__name__, static_folder=None)
app.json.encoder = REDIEncoder
app.json_provider_class = None  # use custom encoder


# Override Flask's JSON serialization to handle Decimal/date
@app.after_request
def _serialize(response):
    return response


# Custom JSON response handling
original_jsonify = jsonify

def patched_jsonify(*args, **kwargs):
    """Ensure all responses use our custom encoder."""
    return original_jsonify(*args, **kwargs)


# Register API blueprints
for blueprint in all_blueprints:
    app.register_blueprint(blueprint)


# Static file serving
@app.route("/")
def index():
    return send_from_directory(STATIC_DIR, "index.html")


@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory(STATIC_DIR, filename)


@app.route("/static/pages/<path:filename>")
def page_files(filename):
    return send_from_directory(STATIC_DIR / "pages", filename)


@app.route("/api/health")
def health():
    return {"ok": True, "database": db.DB_NAME}


# Error handlers
@app.errorhandler(Exception)
def handle_error(e):
    return {"error": str(e)}, getattr(e, "code", 500)


# Custom JSON encoder setup
@app.template_global()
def tojson_filter(obj):
    return json.dumps(obj, cls=REDIEncoder)


# Override the default JSON provider
from flask.json.provider import DefaultJSONProvider

class CustomJSONProvider(DefaultJSONProvider):
    def default(self, o):
        if isinstance(o, decimal.Decimal):
            return float(o)
        if isinstance(o, (datetime.date, datetime.datetime)):
            return o.isoformat()
        return super().default(o)

app.json_provider_class = CustomJSONProvider
app.json = CustomJSONProvider(app)


if __name__ == "__main__":
    db.init_pool()
    print(f"REDI web app running at http://{WEB_HOST}:{WEB_PORT}")
    app.run(host=WEB_HOST, port=WEB_PORT, debug=True)
