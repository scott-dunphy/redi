"""Build a SQLite demo database from the PostgreSQL schema and seed data.

Output: redi_demo.sqlite in the project root.
"""
import os
import re
import sqlite3
import sys
import uuid

ROOT = os.path.dirname(os.path.abspath(__file__))
SCHEMA_FILE = os.path.join(ROOT, "redi_database_schema.sql")
SEED_FILES = [
    os.path.join(ROOT, "redi_test_data.sql"),
    os.path.join(ROOT, "redi_additional_test_data.sql"),
]
OUT_FILE = os.path.join(ROOT, "redi_demo.sqlite")


def strip_block_comments(s: str) -> str:
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.DOTALL)
    # Strip `-- ...` line comments, but preserve them inside string literals.
    out, i, n, in_sq = [], 0, len(s), False
    while i < n:
        c = s[i]
        if c == "'":
            in_sq = not in_sq
            out.append(c)
            i += 1
            continue
        if not in_sq and c == "-" and i + 1 < n and s[i + 1] == "-":
            nl = s.find("\n", i)
            if nl == -1:
                break
            i = nl
            continue
        out.append(c)
        i += 1
    return "".join(out)


def split_statements(sql: str):
    # Simple splitter that respects single-quoted strings and $$ blocks.
    out, buf, i, n = [], [], 0, len(sql)
    in_sq = False
    while i < n:
        c = sql[i]
        if not in_sq and sql.startswith("$$", i):
            # swallow a $$...$$ block
            end = sql.find("$$", i + 2)
            if end == -1:
                break
            buf.append(sql[i : end + 2])
            i = end + 2
            continue
        if c == "'":
            in_sq = not in_sq
            buf.append(c)
            i += 1
            continue
        if c == ";" and not in_sq:
            stmt = "".join(buf).strip()
            if stmt:
                out.append(stmt)
            buf = []
            i += 1
            continue
        buf.append(c)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        out.append(tail)
    return out


def parse_enums(sql: str):
    """Return dict: enum_name -> [values]."""
    enums = {}
    pattern = re.compile(
        r"CREATE\s+TYPE\s+redi\.(\w+)\s+AS\s+ENUM\s*\((.*?)\)",
        re.IGNORECASE | re.DOTALL,
    )
    for m in pattern.finditer(sql):
        name = m.group(1)
        values = re.findall(r"'([^']*)'", m.group(2))
        enums[name] = values
    return enums


def translate_schema(sql: str, enums: dict) -> list:
    sql = strip_block_comments(sql)
    statements = split_statements(sql)
    out = []
    for stmt in statements:
        s = stmt.strip()
        if not s:
            continue
        upper = s.upper()

        # Skip unsupported / irrelevant statements
        skip_prefixes = (
            "CREATE EXTENSION",
            "CREATE SCHEMA",
            "SET ",
            "CREATE TYPE",
            "ALTER TABLE",  # all ALTERs here are RLS
            "CREATE OR REPLACE FUNCTION",
            "CREATE FUNCTION",
            "CREATE OR REPLACE VIEW",  # views use LATERAL -> skip
            "CREATE VIEW",
            "GRANT",
            "REVOKE",
            "COMMENT",
            "BEGIN",
            "COMMIT",
        )
        if any(upper.startswith(p) for p in skip_prefixes):
            continue

        # Replace enum type references `redi.<enum>` with TEXT (before stripping schema)
        for ename in enums:
            s = re.sub(rf"\bredi\.{ename}\b", "TEXT", s, flags=re.IGNORECASE)

        # Strip remaining `redi.` prefix (tables)
        s = re.sub(r"\bredi\.", "", s, flags=re.IGNORECASE)

        # UUID with uuid_generate_v4 default -> TEXT with random hex default
        s = re.sub(
            r"UUID\s+PRIMARY\s+KEY\s+DEFAULT\s+uuid_generate_v4\(\)",
            "TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16))))",
            s,
            flags=re.IGNORECASE,
        )
        s = re.sub(r"\bUUID\b", "TEXT", s, flags=re.IGNORECASE)

        # SERIAL -> INTEGER (PRIMARY KEY handled separately if present)
        s = re.sub(
            r"\bSERIAL\s+PRIMARY\s+KEY\b",
            "INTEGER PRIMARY KEY AUTOINCREMENT",
            s,
            flags=re.IGNORECASE,
        )
        s = re.sub(r"\bSERIAL\b", "INTEGER", s, flags=re.IGNORECASE)
        s = re.sub(r"\bBIGSERIAL\b", "INTEGER", s, flags=re.IGNORECASE)

        # Types SQLite doesn't know but accepts as-is are fine; normalize a few
        s = re.sub(
            r"TIMESTAMP\s+WITH\s+TIME\s+ZONE",
            "TIMESTAMP",
            s,
            flags=re.IGNORECASE,
        )
        s = re.sub(
            r"TIMESTAMP\s+WITHOUT\s+TIME\s+ZONE",
            "TIMESTAMP",
            s,
            flags=re.IGNORECASE,
        )
        s = re.sub(r"\bTIMESTAMPTZ\b", "TIMESTAMP", s, flags=re.IGNORECASE)
        s = re.sub(r"\bNOW\s*\(\s*\)", "CURRENT_TIMESTAMP", s, flags=re.IGNORECASE)
        s = re.sub(r"\bCURRENT_DATE\b", "CURRENT_DATE", s, flags=re.IGNORECASE)

        # uuid_generate_v4() anywhere else -> random hex
        s = re.sub(
            r"uuid_generate_v4\(\)",
            "(lower(hex(randomblob(16))))",
            s,
            flags=re.IGNORECASE,
        )

        # Drop GIN/GIST index clauses
        if re.match(r"CREATE\s+INDEX", s, re.IGNORECASE):
            s = re.sub(r"\s+USING\s+(GIST|GIN|BTREE)\s*", " ", s, flags=re.IGNORECASE)

        # Remove explicit `::TYPE` casts (none expected but be safe)
        s = re.sub(r"::\s*[A-Za-z_][\w\.]*", "", s)

        out.append(s)
    return out


def translate_data(sql: str, enums: dict) -> list:
    sql = strip_block_comments(sql)
    statements = split_statements(sql)
    out = []
    for stmt in statements:
        s = stmt.strip()
        if not s:
            continue
        upper = s.upper()
        if upper.startswith(("BEGIN", "COMMIT", "SET ", "ROLLBACK")):
            continue
        s = re.sub(r"\bredi\.", "", s, flags=re.IGNORECASE)
        s = re.sub(r"::\s*[A-Za-z_][\w\.]*", "", s)
        s = re.sub(r"uuid_generate_v4\(\)", "(lower(hex(randomblob(16))))", s, flags=re.IGNORECASE)
        s = re.sub(r"\bNOW\s*\(\s*\)", "CURRENT_TIMESTAMP", s, flags=re.IGNORECASE)
        # Postgres typed literals: DATE '2021-01-01', TIMESTAMP '...' -> just the string
        s = re.sub(r"\b(DATE|TIMESTAMP|TIMESTAMPTZ|TIME)\s+'", "'", s, flags=re.IGNORECASE)
        # ON CONFLICT ... DO UPDATE SET ... EXCLUDED.x -> excluded.x (SQLite supports this)
        out.append(s)
    return out


def main():
    with open(SCHEMA_FILE) as f:
        schema_sql = f.read()

    enums = parse_enums(schema_sql)
    print(f"Parsed {len(enums)} enum types")

    schema_stmts = translate_schema(schema_sql, enums)

    data_stmts = []
    for path in SEED_FILES:
        if not os.path.exists(path):
            continue
        with open(path) as f:
            data_stmts.extend(translate_data(f.read(), enums))

    if os.path.exists(OUT_FILE):
        os.remove(OUT_FILE)

    conn = sqlite3.connect(OUT_FILE)
    conn.execute("PRAGMA foreign_keys = ON")

    ok, fail = 0, 0
    failures = []
    for stmt in schema_stmts:
        try:
            conn.execute(stmt)
            ok += 1
        except sqlite3.Error as e:
            fail += 1
            failures.append((str(e), stmt[:200]))
    conn.commit()
    print(f"Schema: {ok} ok, {fail} failed")

    ok, fail = 0, 0
    for stmt in data_stmts:
        try:
            conn.execute(stmt)
            ok += 1
        except sqlite3.Error as e:
            fail += 1
            failures.append((str(e), stmt[:200]))
    conn.commit()
    print(f"Data:   {ok} ok, {fail} failed")

    if failures:
        print(f"\nFirst {min(10, len(failures))} failures:")
        for err, s in failures[:10]:
            print(f"  - {err}")
            print(f"    {s!r}")

    # Summary row counts
    cur = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    )
    tables = [r[0] for r in cur.fetchall()]
    print(f"\nTables ({len(tables)}):")
    for t in tables:
        n = conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
        print(f"  {t:40s} {n}")

    conn.close()
    print(f"\nWrote {OUT_FILE}")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
