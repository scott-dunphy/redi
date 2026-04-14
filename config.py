import os
from dotenv import load_dotenv

load_dotenv()

DB_NAME = os.environ.get("PGDATABASE", "redi")
DB_USER = os.environ.get("PGUSER", os.environ.get("USER", "scottdunphy"))
DB_PASSWORD = os.environ.get("PGPASSWORD", "")
DB_HOST = os.environ.get("PGHOST", "localhost")
DB_PORT = os.environ.get("PGPORT", "5432")
WEB_HOST = os.environ.get("REDI_WEB_HOST", "127.0.0.1")
WEB_PORT = int(os.environ.get("REDI_WEB_PORT", "8000"))
