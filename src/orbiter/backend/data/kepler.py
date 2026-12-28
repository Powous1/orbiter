"""Backend for querying SQLite databases in the 'unfinished tasks' folder.

No UI code. Every function returns plain Python data (JSON-friendly unless a
database holds BLOBs), so it can sit behind Tkinter, Flask, Streamlit, etc.
"""
import sqlite3
import time
from contextlib import closing
from pathlib import Path

DB_FOLDER = Path(__file__).parent / "unfinished tasks"
EXTENSIONS = {".db", ".sqlite", ".sqlite3"}


def list_databases(folder=DB_FOLDER):
    """Return the database filenames in the folder, sorted."""
    folder = Path(folder)
    if not folder.is_dir():
        return []
    return sorted(p.name for p in folder.iterdir()
                  if p.is_file() and p.suffix.lower() in EXTENSIONS)


def _connect(db_name, folder=DB_FOLDER, write=False):
    # Only accept names that are really in the folder (blocks ../ paths)
    if db_name not in list_databases(folder):
        raise FileNotFoundError(f"Database not found: {db_name}")
    uri = (Path(folder) / db_name).resolve().as_uri()
    conn = sqlite3.connect(f"{uri}?mode={'rw' if write else 'ro'}", uri=True)

    # ATTACH would let a query open or create files outside the folder
    def authorize(action, *_):
        return sqlite3.SQLITE_DENY if action == sqlite3.SQLITE_ATTACH else sqlite3.SQLITE_OK

    conn.set_authorizer(authorize)
    return conn


def run_query(db_name, sql, params=(), *, write=False, max_rows=500,
              timeout=5.0, folder=DB_FOLDER):
    """Run one SQL statement. Read-only unless write=True.

    Returns {ok, columns, rows, truncated, rows_affected, error}.
    Use ? placeholders and params for values typed into form fields.
    """
    result = {"ok": False, "columns": [], "rows": [], "truncated": False,
              "rows_affected": 0, "error": None}
    try:
        with closing(_connect(db_name, folder, write)) as conn:
            deadline = time.monotonic() + timeout
            # Stop runaway queries so a UI doesn't hang
            conn.set_progress_handler(lambda: time.monotonic() > deadline, 1000)
            with conn:  # commit on success, roll back on error
                cur = conn.execute(sql, params)
                if cur.description:
                    result["columns"] = [c[0] for c in cur.description]
                    rows = cur.fetchmany(max_rows + 1)
                    result["truncated"] = len(rows) > max_rows
                    result["rows"] = [list(r) for r in rows[:max_rows]]
                    cur.fetchall() if write else None  # finish RETURNING writes
                result["rows_affected"] = max(cur.rowcount, 0)
        result["ok"] = True
    except (sqlite3.Error, sqlite3.Warning, FileNotFoundError, ValueError) as e:
        result.update(columns=[], rows=[], truncated=False, error=str(e))
    return result


def list_tables(db_name, folder=DB_FOLDER):
    """Return table and view names."""
    res = run_query(db_name,
                    "SELECT name FROM sqlite_master WHERE type IN ('table','view') "
                    "AND name NOT LIKE 'sqlite_%' ORDER BY name",
                    folder=folder)
    if not res["ok"]:
        raise RuntimeError(res["error"])
    return [r[0] for r in res["rows"]]


def get_schema(db_name, table, folder=DB_FOLDER):
    """Return column info for a table."""
    res = run_query(db_name, 'SELECT name, type, "notnull", pk FROM pragma_table_info(?)',
                    (table,), folder=folder)
    if not res["ok"]:
        raise RuntimeError(res["error"])
    return [{"name": n, "type": t, "not_null": bool(nn), "primary_key": bool(pk)}
            for n, t, nn, pk in res["rows"]]


# ---- In-memory databases (nothing written to disk). Python 3.11+ and pandas ----
'''this will help in reading any published dbs (i.e any dbs of tasks in dataframe objects)
chosen by the user for them to also read and observe'''
def df_to_db_bytes(df, table="tasks", index=False):
    """Turn a DataFrame into a SQLite database, returned as bytes.

    Pass a {table_name: DataFrame} dict as df to create several tables.
    Column types are inferred; PRIMARY KEY / NOT NULL are not added.
    """
    frames = df if isinstance(df, dict) else {table: df}
    with closing(sqlite3.connect(":memory:")) as conn:
        for name, frame in frames.items():
            frame.to_sql(name, conn, index=index)
        conn.commit()
        return conn.serialize()


def query_db_bytes(data, sql, params=(), max_rows=500):
    """Run a query on database bytes. Changes are discarded; data is untouched."""
    with closing(sqlite3.connect(":memory:")) as conn:
        try:
            conn.deserialize(data)
            conn.set_authorizer(
                lambda action, *_: sqlite3.SQLITE_DENY
                if action == sqlite3.SQLITE_ATTACH else sqlite3.SQLITE_OK)
            deadline = time.monotonic() + 5.0
            conn.set_progress_handler(lambda: time.monotonic() > deadline, 1000)
            cur = conn.execute(sql, params)
            columns = [c[0] for c in cur.description or []]
            rows = cur.fetchmany(max_rows + 1) if columns else []
            return {"ok": True, "columns": columns,
                    "rows": [list(r) for r in rows[:max_rows]],
                    "truncated": len(rows) > max_rows,
                    "rows_affected": max(cur.rowcount, 0), "error": None}
        except (sqlite3.Error, sqlite3.Warning, ValueError) as e:
            return {"ok": False, "columns": [], "rows": [], "truncated": False,
                    "rows_affected": 0, "error": str(e)}