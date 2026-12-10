"""SQLite persistence with explicit transactions and referential integrity."""

from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
import sqlite3

from flask import current_app, g
from werkzeug.security import generate_password_hash


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK(length(trim(name)) BETWEEN 1 AND 120),
    login TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin', 'user'))
);
CREATE TABLE IF NOT EXISTS licenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL CHECK(length(trim(name)) BETWEEN 1 AND 200),
    type TEXT NOT NULL CHECK(type IN ('Подписка', 'Бессрочная')),
    total INTEGER NOT NULL CHECK(total BETWEEN 1 AND 9007199254740991),
    price REAL NOT NULL CHECK(price >= 0),
    expires TEXT NOT NULL DEFAULT '',
    CHECK(type != 'Подписка' OR length(expires) = 10)
);
CREATE TABLE IF NOT EXISTS installations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lic INTEGER NOT NULL REFERENCES licenses(id) ON DELETE CASCADE,
    room TEXT NOT NULL CHECK(length(trim(room)) BETWEEN 1 AND 80),
    count INTEGER NOT NULL CHECK(count BETWEEN 1 AND 9007199254740991)
);
CREATE INDEX IF NOT EXISTS installations_license ON installations(lic);
CREATE TABLE IF NOT EXISTS settings (
    id INTEGER PRIMARY KEY CHECK(id = 1),
    warn_days INTEGER NOT NULL CHECK(warn_days BETWEEN 1 AND 3650),
    budget_months INTEGER NOT NULL CHECK(budget_months BETWEEN 1 AND 60)
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS sessions_user ON sessions(user_id);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id),
    action TEXT NOT NULL,
    resource TEXT NOT NULL,
    resource_id INTEGER,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
"""


def get_db():
    """Return a request-local connection; all writes use transaction()."""
    if "db" not in g:
        connection = sqlite3.connect(current_app.config["DATABASE"], timeout=15)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 15000")
        g.db = connection
    return g.db


def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


@contextmanager
def transaction():
    """Commit every write together, or roll the entire operation back."""
    connection = get_db()
    try:
        connection.execute("BEGIN IMMEDIATE")
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise


def init_db():
    database = current_app.config["DATABASE"]
    if database != ":memory:":
        Path(database).parent.mkdir(parents=True, exist_ok=True)
    connection = get_db()
    connection.execute("PRAGMA journal_mode = WAL")
    connection.executescript(SCHEMA)
    connection.commit()
    with transaction() as connection:
        connection.execute(
            "INSERT OR IGNORE INTO settings(id, warn_days, budget_months) VALUES(1, 60, 12)"
        )
        if not connection.execute("SELECT 1 FROM users WHERE role = 'admin' LIMIT 1").fetchone():
            password = current_app.config.get("ADMIN_PASSWORD")
            if not password:
                raise RuntimeError("An initial admin password is required. Run python app.py or set APP_ADMIN_PASSWORD.")
            if connection.execute("SELECT 1 FROM users WHERE login = 'admin'").fetchone():
                raise RuntimeError("The reserved admin login already exists without administrator privileges.")
            from .validation import validate_password

            validate_password(password)
            connection.execute(
                "INSERT INTO users(name, login, password_hash, role) VALUES(?, ?, ?, ?)",
                ("Администратор кафедры", "admin", generate_password_hash(password), "admin"),
            )
        if (
            current_app.config.get("SEED_DEMO", True)
            and not connection.execute("SELECT 1 FROM licenses LIMIT 1").fetchone()
            and not connection.execute("SELECT 1 FROM audit_log LIMIT 1").fetchone()
        ):
            today = date.today()
            licenses = [
                ("MATLAB", "Подписка", 25, 150000, (today + timedelta(days=20)).isoformat()),
                ("AutoCAD", "Подписка", 15, 280000, (today + timedelta(days=75)).isoformat()),
                ("Компас-3D", "Бессрочная", 20, 95000, ""),
                ("SolidWorks", "Подписка", 10, 320000, (today - timedelta(days=12)).isoformat()),
            ]
            ids = []
            for record in licenses:
                cursor = connection.execute(
                    "INSERT INTO licenses(name, type, total, price, expires) VALUES(?, ?, ?, ?, ?)",
                    record,
                )
                ids.append(cursor.lastrowid)
            connection.executemany(
                "INSERT INTO installations(lic, room, count) VALUES(?, ?, ?)",
                [
                    (ids[0], "101", 12), (ids[0], "214", 15),
                    (ids[1], "101", 8), (ids[1], "305", 5),
                    (ids[2], "214", 18), (ids[3], "305", 7),
                ],
            )
