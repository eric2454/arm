"""Lab 8: durable SQLite CRUD, foreign keys and atomic rollback."""

import sqlite3
from contextlib import closing

import pytest

from werkzeug.security import check_password_hash

from conftest import ADMIN_PASSWORD
from app import create_app


pytestmark = pytest.mark.database


@pytest.fixture
def connection(app):
    database = sqlite3.connect(app.config["DATABASE"])
    database.execute("PRAGMA foreign_keys = ON")
    yield database
    database.close()


def test_database_crud_survives_commit_and_reconnect(app, connection):
    inserted = connection.execute(
        "INSERT INTO licenses (name, type, total, price, expires) VALUES (?, ?, ?, ?, ?)",
        ("Database integration", "Бессрочная", 1, 0, ""),
    ).lastrowid
    connection.commit()
    with closing(sqlite3.connect(app.config["DATABASE"])) as reopened:
        assert reopened.execute("SELECT total FROM licenses WHERE id = ?", (inserted,)).fetchone() == (1,)
        reopened.execute("UPDATE licenses SET total = ? WHERE id = ?", (7, inserted))
        reopened.commit()
        assert reopened.execute("SELECT total FROM licenses WHERE id = ?", (inserted,)).fetchone() == (7,)
        reopened.execute("DELETE FROM licenses WHERE id = ?", (inserted,))
        reopened.commit()
        assert reopened.execute("SELECT id FROM licenses WHERE id = ?", (inserted,)).fetchone() is None


def test_failed_transaction_rolls_back_every_write(connection):
    before = connection.execute("SELECT id, name, total FROM licenses ORDER BY id").fetchall()
    with pytest.raises(sqlite3.IntegrityError):
        with connection:
            connection.execute("UPDATE licenses SET total = total + 10 WHERE id = ?", (1,))
            connection.execute(
                "INSERT INTO licenses (name, type, total, price, expires) VALUES (?, ?, ?, ?, ?)",
                (None, "Бессрочная", 1, 0, ""),
            )
    after = connection.execute("SELECT id, name, total FROM licenses ORDER BY id").fetchall()
    assert after == before


def test_required_name_constraint_rejects_empty_value(connection):
    with pytest.raises(sqlite3.IntegrityError):
        with connection:
            connection.execute(
                "INSERT INTO licenses (name, type, total, price, expires) VALUES (?, ?, ?, ?, ?)",
                ("", "Бессрочная", 1, 0, ""),
            )


def test_foreign_key_rejects_orphan_installation(connection):
    before = connection.execute("SELECT COUNT(*) FROM installations").fetchone()[0]
    with pytest.raises(sqlite3.IntegrityError):
        with connection:
            connection.execute(
                "INSERT INTO installations (lic, room, count) VALUES (?, ?, ?)",
                (999999, "Missing license", 1),
            )
    assert connection.execute("SELECT COUNT(*) FROM installations").fetchone()[0] == before


def test_database_cascade_removes_installations(connection):
    assert connection.execute("SELECT COUNT(*) FROM installations WHERE lic = ?", (1,)).fetchone()[0] > 0
    with connection:
        connection.execute("DELETE FROM licenses WHERE id = ?", (1,))
    assert connection.execute("SELECT COUNT(*) FROM installations WHERE lic = ?", (1,)).fetchone()[0] == 0


def test_passwords_are_salted_hashes_and_raw_tokens_are_not_stored(connection, http, admin_token):
    password_hash = connection.execute("SELECT password_hash FROM users WHERE login = ?", ("admin",)).fetchone()[0]
    assert password_hash != ADMIN_PASSWORD
    assert check_password_hash(password_hash, ADMIN_PASSWORD)
    token_hash = connection.execute("SELECT token_hash FROM sessions").fetchone()[0]
    assert token_hash != admin_token
    assert ADMIN_PASSWORD not in password_hash


def test_database_integrity_check_succeeds(connection):
    assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
    assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_fresh_server_requires_explicit_admin_password(tmp_path):
    with pytest.raises(RuntimeError):
        create_app({"DATABASE": str(tmp_path / "no-password.sqlite3"), "ADMIN_PASSWORD": None, "TESTING": True})


def test_existing_database_reopens_without_replacing_admin_password(app, connection):
    before = connection.execute("SELECT password_hash FROM users WHERE login = ?", ("admin",)).fetchone()[0]
    reopened = create_app({"DATABASE": app.config["DATABASE"], "ADMIN_PASSWORD": None, "TESTING": True})
    with closing(sqlite3.connect(reopened.config["DATABASE"])) as database:
        after = database.execute("SELECT password_hash FROM users WHERE login = ?", ("admin",)).fetchone()[0]
        assert database.execute("SELECT COUNT(*) FROM users").fetchone() == (1,)
    assert after == before


@pytest.mark.integration
def test_api_transaction_rolls_back_license_when_audit_write_fails(connection, http, admin_token, license_data):
    before = http("GET", "/api/licenses", admin_token).json()["licenses"]
    connection.execute(
        "CREATE TRIGGER lab8_force_failure BEFORE INSERT ON audit_log "
        "BEGIN SELECT RAISE(ABORT, 'intentional laboratory transaction failure'); END"
    )
    connection.commit()
    response = http("POST", "/api/licenses", admin_token, json=license_data)
    assert response.status_code == 400
    assert response.json() == {"error": "The operation violates data integrity"}
    assert http("GET", "/api/licenses", admin_token).json()["licenses"] == before
    assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
