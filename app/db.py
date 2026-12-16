# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""SQLite connection handling.

One connection per request, opened on first use and closed when the request ends.
Every connection turns foreign keys on, because SQLite leaves them off by default.
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

import click
from flask import current_app, g

DB_DIR = Path(__file__).resolve().parent.parent / "db"


def connect(path):
    # isolation_level=None: single statements commit on their own, and multi-table
    # writes go through transaction() below, which issues BEGIN/COMMIT itself.
    conn = sqlite3.connect(path, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(_error=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


@contextmanager
def transaction(conn):
    """Run a block as one transaction: commit if it finishes, roll back if anything fails."""
    try:
        conn.execute("BEGIN")
        yield conn
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise


def run_sql_file(conn, filename):
    conn.executescript((DB_DIR / filename).read_text(encoding="utf-8"))


def init_database(path, with_seed=True):
    conn = connect(path)
    try:
        run_sql_file(conn, "schema.sql")
        if with_seed:
            run_sql_file(conn, "seed.sql")
    finally:
        conn.close()


@click.command("init-db")
@click.option("--no-seed", is_flag=True, help="Create empty tables without sample data.")
def init_db_command(no_seed):
    """Create (or reset) the SQLite database from db/schema.sql and db/seed.sql."""
    path = current_app.config["DATABASE"]
    init_database(path, with_seed=not no_seed)
    click.echo(f"Created {path}" + ("" if no_seed else " with sample data"))


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
