import psycopg2
import psycopg2.extras
import psycopg2.pool
from config import DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT

pool = None


def init_pool():
    global pool
    pool = psycopg2.pool.ThreadedConnectionPool(
        minconn=1,
        maxconn=10,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT,
        options="-c search_path=redi,public",
    )


def get_conn():
    return pool.getconn()


def put_conn(conn):
    pool.putconn(conn)


def fetch_rows(sql, params=None):
    conn = get_conn()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
        conn.commit()
        return [dict(r) for r in rows]
    except Exception:
        conn.rollback()
        raise
    finally:
        put_conn(conn)


def fetch_one(sql, params=None):
    conn = get_conn()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params)
            row = cur.fetchone()
        conn.commit()
        return dict(row) if row else None
    except Exception:
        conn.rollback()
        raise
    finally:
        put_conn(conn)


def execute(sql, params=None):
    conn = get_conn()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params)
            try:
                result = cur.fetchone()
            except psycopg2.ProgrammingError:
                result = None
        conn.commit()
        return dict(result) if result else None
    except Exception:
        conn.rollback()
        raise
    finally:
        put_conn(conn)


def fetch_enums():
    return fetch_rows("""
        SELECT t.typname AS enum_name,
               array_agg(e.enumlabel ORDER BY e.enumsortorder) AS values
        FROM pg_type t
        JOIN pg_enum e ON t.oid = e.enumtypid
        JOIN pg_namespace n ON t.typnamespace = n.oid
        WHERE n.nspname = 'redi'
        GROUP BY t.typname
        ORDER BY t.typname
    """)


def fetch_table_columns(table_name):
    return fetch_rows("""
        SELECT column_name, data_type, udt_name, is_nullable, column_default
        FROM information_schema.columns
        WHERE table_schema = 'redi' AND table_name = %s
        ORDER BY ordinal_position
    """, (table_name,))
