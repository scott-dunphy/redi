# REDI Web Admin

This project includes a lightweight web frontend for managing the REDI
PostgreSQL database.

## What It Does

- lists funds with latest quarter NAV and active investment counts
- lists assets with latest quarter market values
- creates and updates records in `redi.fund`
- creates and updates records in `redi.asset`

The app uses only the Python standard library and the local `psql` CLI that is
already installed on your Mac.

## Run

Start the local admin server:

```bash
.venv/bin/python server.py
```

Then open:

```text
http://127.0.0.1:8000
```

## Environment

Optional environment variables:

- `REDI_WEB_HOST` default `127.0.0.1`
- `REDI_WEB_PORT` default `8000`
- `PGDATABASE` default `redi`
- `PGUSER` default current shell user
- `PSQL_BIN` default `/opt/homebrew/opt/postgresql@18/bin/psql`

Example:

```bash
PGUSER=scottdunphy PGDATABASE=redi .venv/bin/python server.py
```

## Notes

- The app assumes the `redi` schema has already been created with
  [redi_database_schema.sql](/Users/scottdunphy/PycharmProjects/REDI/redi_database_schema.sql).
- The UI is intentionally narrow: it focuses on the core master tables first.
- Database writes are executed through `psql`, so local DB access must work from
  your terminal user.
