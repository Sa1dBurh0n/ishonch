import sqlite3
import time
from contextlib import contextmanager

from .config import cfg
from .locale import categories

pool = None


class Postgres:
    def __init__(self, conn):
        self.conn = conn

    def execute(self, sql, params=()):
        return self.conn.execute(sql.replace("?", "%s"), params)

    def executescript(self, script):
        for stmt in script.split(";"):
            if stmt.strip() and not stmt.strip().startswith("PRAGMA"):
                self.execute(stmt.replace("id INTEGER PRIMARY KEY", "id BIGSERIAL PRIMARY KEY"))


@contextmanager
def connection():
    if cfg.database_url:
        if pool is None:
            raise RuntimeError("Database is not initialized")
        with pool.connection() as conn:
            conn.execute("SET LOCAL search_path TO ishonch")
            yield Postgres(conn)
        return
    cfg.db_path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(cfg.db_path, timeout=5)
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()


def init():
    global pool
    if cfg.database_url and pool is None:
        from psycopg.rows import dict_row
        from psycopg_pool import ConnectionPool

        pool = ConnectionPool(
            cfg.database_url,
            min_size=0,
            max_size=4,
            timeout=15,
            max_idle=90,
            check=ConnectionPool.check_connection,
            kwargs={"row_factory": dict_row, "prepare_threshold": None, "connect_timeout": 10},
        )
        with pool.connection() as conn:
            conn.execute("CREATE SCHEMA IF NOT EXISTS ishonch")
    with connection() as db:
        db.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS prefs(uid TEXT PRIMARY KEY, lang TEXT DEFAULT 'ru',
          history INTEGER DEFAULT 0, cloud INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS results(id INTEGER PRIMARY KEY, uid TEXT, time INTEGER,
          kind TEXT, category TEXT, score INTEGER, level TEXT);
        CREATE INDEX IF NOT EXISTS by_user ON results(uid,id);
        CREATE TABLE IF NOT EXISTS feedback(token TEXT PRIMARY KEY, category TEXT, level TEXT);
        CREATE TABLE IF NOT EXISTS limits(uid TEXT PRIMARY KEY, minute INTEGER, count INTEGER);
        CREATE TABLE IF NOT EXISTS deliveries(update_key TEXT PRIMARY KEY, received BIGINT);
        """)


def allow(uid, maximum=15):
    minute = int(time.time() // 60)
    with connection() as db:
        db.execute("DELETE FROM limits WHERE minute<>?", (minute,))
        db.execute(
            "INSERT INTO limits VALUES(?,?,1) ON CONFLICT(uid) DO UPDATE SET count=limits.count+1",
            (uid, minute),
        )
        return db.execute("SELECT count FROM limits WHERE uid=?", (uid,)).fetchone()["count"] <= maximum


def prefs(uid, **updates):
    with connection() as db:
        if updates:
            db.execute("INSERT INTO prefs(uid) VALUES(?) ON CONFLICT(uid) DO NOTHING", (uid,))
        for key in ("lang", "history", "cloud"):
            if key in updates:
                value = updates[key] if key == "lang" else int(updates[key])
                db.execute(f"UPDATE prefs SET {key}=? WHERE uid=?", (value, uid))
        row = db.execute("SELECT * FROM prefs WHERE uid=?", (uid,)).fetchone()
        return dict(
            lang=row["lang"] if row else "ru",
            history=bool(row and row["history"]),
            cloud=bool(row and row["cloud"]),
        )


def history(uid):
    with connection() as db:
        return [
            dict(dict(r), category=categories[r["category"]])
            for r in db.execute(
                "SELECT id,time,kind,category,score,level FROM results WHERE uid=? ORDER BY id DESC",
                (uid,),
            )
        ]


def remove(uid, entry=None):
    with connection() as db:
        if entry is None:
            db.execute("DELETE FROM results WHERE uid=?", (uid,))
        else:
            db.execute("DELETE FROM results WHERE uid=? AND id=?", (uid, entry))


def save(uid, kind, category, score, level):
    with connection() as db:
        db.execute(
            """INSERT INTO results(uid,time,kind,category,score,level)
                   SELECT uid,?,?,?,?,? FROM prefs WHERE uid=? AND history=1""",
            (int(time.time()), kind, category, score, level, uid),
        )


def feedback(token, category, level):
    with connection() as db:
        db.execute(
            "INSERT INTO feedback VALUES(?,?,?) ON CONFLICT(token) DO NOTHING", (token, category, level)
        )


def begin_delivery(key):
    with connection() as db:
        now = int(time.time())
        db.execute("DELETE FROM deliveries WHERE received<?", (now - 172800,))
        return (
            db.execute(
                "INSERT INTO deliveries VALUES(?,?) ON CONFLICT(update_key) DO NOTHING", (key, now)
            ).rowcount
            == 1
        )


def retry_delivery(key):
    with connection() as db:
        db.execute("DELETE FROM deliveries WHERE update_key=?", (key,))
