"""Save and read monitoring results in SQLite."""

import sqlite3
from datetime import datetime, timezone

DB = "uptime.db"


def now():
  return datetime.now(timezone.utc).isoformat(timespec="seconds")


def open_db(path=DB):
  db = sqlite3.connect(path)
  db.row_factory = sqlite3.Row    # read columns by name
  db.execute("PRAGMA journal_mode=WAL")    # API can read while monitor writes
  db.executescript("""
      CREATE TABLE IF NOT EXISTS checks (
                  id INTEGER PRIMARY KEY, url TEXT, location TEXT, checked_at TEXT,
                  ok INTEGER, status_code INTEGER, response_ms REAL, error TEXT); 
      CREATE TABLE IF NOT EXISTS alerts (
                  id INTEGER PRIMARY KEY, url TEXT, created_at TEXT, message TEXT);
""")
  return db


def save_check(db, url, ok, status_code, response_ms, error, location="laptop"):
  with db:    # saves the change, or undoes it if something fails
    db.execute(
      "INSERT INTO checks (url, location, checked_at, ok, status_code,"
      " response_ms, error) VALUES (?, ?, ?, ?, ?, ?, ?)",
      (url, location, now(), int(ok), status_code, response_ms, error))
    

def failures_in_a_row(db, url):
  """Count failed checks since the last successful one."""
  row = db.execute(
    "SELECT COUNT(*) FROM checks WHERE url = ? AND id > "
    "COALESCE((SELECT MAX(id) FROM checks WHERE url = ? AND ok = 1), 0)",
    (url, url)).fetchone()
  return row[0]


def save_alert(db, url, message):
  with db:
    db.execute("INSERT INTO alerts (url, created_at, message) VALUES (?, ?, ?)",
               (url, now(), message))
    

def summary(db):
  """One line of results for each address."""
  rows = db.execute("""
        SELECT url, COUNT(*) AS checks,
                    ROUND(100.0 * AVG(ok), 2) AS uptime_percent,
                    ROUND(AVG(CASE WHEN ok = 1 THEN response_ms END)) AS avg_ms,
                    ROUND(MAX(response_ms)) AS slowest_ms
        FROM checks GROUP BY url ORDER BY url""")
  return [dict(r) for r in rows]


def history(db, url, limit=20):
  rows = db.execute("SELECT * FROM checks WHERE url = ? ORDER BY id DESC LIMIT ?",
                    (url, limit))
  return [dict(r) for r in rows]


def alerts(db):
  return [dict(r) for r in db.execute("SELECT * FROM alerts ORDER BY id DESC")]