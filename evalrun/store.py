"""SQLite storage for eval runs and per-case results."""
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    cases_path TEXT NOT NULL,
    scorer TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS results (
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    case_name TEXT NOT NULL,
    prompt TEXT NOT NULL,
    passed INTEGER NOT NULL
);
"""


def connect(db_path):
    path = Path(db_path)
    if path.parent and not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    return conn


def record_run(conn, cases_path, scorer, rows, created_at):
    """rows is an iterable of (case_name, prompt, passed)."""
    cursor = conn.execute(
        "INSERT INTO runs (created_at, cases_path, scorer) VALUES (?, ?, ?)",
        (created_at, str(cases_path), scorer),
    )
    run_id = cursor.lastrowid
    conn.executemany(
        "INSERT INTO results (run_id, case_name, prompt, passed) VALUES (?, ?, ?, ?)",
        [(run_id, name, prompt, int(passed)) for name, prompt, passed in rows],
    )
    conn.commit()
    return run_id


def summarize(conn, run_id):
    total, passed = conn.execute(
        "SELECT COUNT(*), COALESCE(SUM(passed), 0) FROM results WHERE run_id = ?",
        (run_id,),
    ).fetchone()
    return {"run_id": run_id, "total": total, "passed": passed, "failed": total - passed}


def latest_run(conn):
    row = conn.execute("SELECT id FROM runs ORDER BY id DESC LIMIT 1").fetchone()
    return row[0] if row else None
