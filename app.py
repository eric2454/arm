"""Local Flask server for Lab 8: API, SQLite, authentication and the existing UI."""

from functools import wraps
import getpass
import hashlib
import os
from pathlib import Path
import secrets
import sqlite3
import time

from flask import Flask, g, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

from backend.db import close_db, get_db, init_db, transaction
from backend.quality import project_snapshot
from backend.validation import (
    ValidationError, credentials, installation_record, integer, json_object,
    license_record, text, validate_password,
)


ROOT = Path(__file__).resolve().parent
HTML_FILE = "Учёт лицензий ПО — Кафедра.html"
ASSETS = frozenset({
    "i18n.js", "footer.js", "footer.css", "improvements.css", "mobile.css", "server.js",
    "lab8.js", "lab8.css", "lab8-report.html", "lab8-results.js",
})


def token_hash(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def require_auth(admin=False):
    def decorate(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            authorization = request.headers.get("Authorization", "")
            if not authorization.startswith("Bearer "):
                return jsonify(error="Authentication required"), 401
            raw_token = authorization[7:]
            if not raw_token or len(raw_token) > 256:
                return jsonify(error="Invalid or expired session"), 401
            digest = token_hash(raw_token)
            user = get_db().execute(
                "SELECT users.id, users.name, users.login, users.role FROM users "
                "JOIN sessions ON sessions.user_id = users.id "
                "WHERE sessions.token_hash = ? AND sessions.expires_at > ?",
                (digest, time.time()),
            ).fetchone()
            if user is None:
                return jsonify(error="Invalid or expired session"), 401
            g.user = dict(user)
            g.token_hash = digest
            if admin and g.user["role"] != "admin":
                return jsonify(error="Administrator access required"), 403
            return view(*args, **kwargs)
        return wrapped
    return decorate


def create_app(test_config=None):
    app = Flask(__name__, static_folder=None)
    app.config.from_mapping(
        DATABASE=os.environ.get("APP_DATABASE", str(ROOT / "instance" / "licenses.sqlite3")),
        ADMIN_PASSWORD=os.environ.get("APP_ADMIN_PASSWORD"),
        SEED_DEMO=True,
        MAX_CONTENT_LENGTH=64 * 1024,
        SESSION_TTL_SECONDS=8 * 60 * 60,
        PROPAGATE_EXCEPTIONS=False,
        REPORTS_DIR=ROOT / "reports",
    )
    if test_config:
        app.config.update(test_config)
    app.json.ensure_ascii = False
    app.teardown_appcontext(close_db)

    with app.app_context():
        init_db()

    def rows(query, parameters=()):
        return [dict(row) for row in get_db().execute(query, parameters).fetchall()]

    def audit(connection, action, resource, resource_id=None):
        connection.execute(
            "INSERT INTO audit_log(user_id, action, resource, resource_id) VALUES(?, ?, ?, ?)",
            (g.user["id"], action, resource, resource_id),
        )

    def issue_session(connection, user):
        token = secrets.token_urlsafe(32)
        connection.execute("DELETE FROM sessions WHERE expires_at <= ?", (time.time(),))
        connection.execute(
            "INSERT INTO sessions(token_hash, user_id, expires_at) VALUES(?, ?, ?)",
            (token_hash(token), user["id"], time.time() + app.config["SESSION_TTL_SECONDS"]),
        )
        return {"token": token, "user": {field: user[field] for field in ("id", "name", "login", "role")}}

    @app.after_request
    def security_headers(response):
        embedded_report = request.path == "/lab8-report.html"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN" if embedded_report else "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        # The original UI uses inline handlers; retain them while blocking external scripts.
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; connect-src 'self'; frame-src 'self'; object-src 'none'; base-uri 'self'; "
            + ("frame-ancestors 'self'" if embedded_report else "frame-ancestors 'none'")
        )
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(ValidationError)
    def validation_error(error):
        return jsonify(error=str(error)), 400

    @app.errorhandler(sqlite3.IntegrityError)
    def integrity_error(_error):
        return jsonify(error="The operation violates data integrity"), 400

    @app.errorhandler(sqlite3.OperationalError)
    def database_error(_error):
        app.logger.warning("Database operation unavailable")
        return jsonify(error="Database temporarily unavailable"), 503

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error=error.name), error.code

    @app.errorhandler(Exception)
    def unexpected_error(_error):
        # Do not include payloads, passwords, bearer tokens, SQL or tracebacks in logs.
        app.logger.error("Unexpected server error")
        return jsonify(error="Internal server error"), 500

    @app.get("/")
    def index():
        return send_from_directory(ROOT, HTML_FILE)

    @app.get("/<path:filename>")
    def asset(filename):
        if filename not in ASSETS:
            return jsonify(error="Not found"), 404
        return send_from_directory(ROOT, filename)

    @app.get("/api/health")
    def health():
        get_db().execute("SELECT 1").fetchone()
        return jsonify(status="ok")

    @app.post("/api/auth/register")
    def register():
        data = json_object()
        if "role" in data and data["role"] != "user":
            raise ValidationError("Registration cannot assign privileged roles")
        login, password = credentials(data, registration=True)
        name = text(data.get("name"), "Name", 120)
        if login == "admin":
            return jsonify(error="Login is already registered"), 409
        password_digest = generate_password_hash(password)
        with transaction() as connection:
            if connection.execute("SELECT 1 FROM users WHERE login = ?", (login,)).fetchone():
                return jsonify(error="Login is already registered"), 409
            cursor = connection.execute(
                "INSERT INTO users(name, login, password_hash, role) VALUES(?, ?, ?, 'user')",
                (name, login, password_digest),
            )
            user = connection.execute("SELECT id, name, login, role FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone()
            result = issue_session(connection, user)
        return jsonify(result), 201

    @app.post("/api/auth/login")
    def login():
        login_name, password = credentials(json_object())
        user = get_db().execute("SELECT * FROM users WHERE login = ?", (login_name,)).fetchone()
        if user is None or not check_password_hash(user["password_hash"], password):
            return jsonify(error="Invalid login or password"), 401
        with transaction() as connection:
            result = issue_session(connection, user)
        return jsonify(result)

    @app.post("/api/auth/logout")
    @require_auth()
    def logout():
        with transaction() as connection:
            connection.execute("DELETE FROM sessions WHERE token_hash = ?", (g.token_hash,))
        return "", 204

    @app.get("/api/auth/me")
    @require_auth()
    def me():
        return jsonify(user=g.user)

    @app.get("/api/state")
    @require_auth()
    def state():
        # A read transaction returns one consistent snapshot across all three tables.
        connection = get_db()
        connection.execute("BEGIN")
        try:
            settings = connection.execute("SELECT * FROM settings WHERE id = 1").fetchone()
            result = {
                "user": g.user,
                "licenses": rows("SELECT * FROM licenses ORDER BY id"),
                "installs": rows("SELECT * FROM installations ORDER BY id"),
                "warnDays": settings["warn_days"],
                "budgetMonths": settings["budget_months"],
            }
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        return jsonify(result)

    @app.get("/api/licenses")
    @require_auth()
    def list_licenses():
        return jsonify(licenses=rows("SELECT * FROM licenses ORDER BY id"))

    @app.get("/api/quality")
    @require_auth()
    def quality():
        return jsonify(project_snapshot(get_db(), g.user, app.config["REPORTS_DIR"]))

    @app.get("/api/licenses/<int:license_id>")
    @require_auth()
    def get_license(license_id):
        license_row = get_db().execute("SELECT * FROM licenses WHERE id = ?", (license_id,)).fetchone()
        if license_row is None:
            return jsonify(error="License not found"), 404
        return jsonify(license=dict(license_row))

    @app.post("/api/licenses")
    @require_auth(admin=True)
    def create_license():
        record = license_record(json_object())
        with transaction() as connection:
            cursor = connection.execute(
                "INSERT INTO licenses(name, type, total, price, expires) VALUES(?, ?, ?, ?, ?)", record
            )
            license_id = cursor.lastrowid
            audit(connection, "create", "license", license_id)
            result = dict(connection.execute("SELECT * FROM licenses WHERE id = ?", (license_id,)).fetchone())
        return jsonify(license=result), 201

    @app.put("/api/licenses/<int:license_id>")
    @require_auth(admin=True)
    def update_license(license_id):
        record = license_record(json_object())
        with transaction() as connection:
            cursor = connection.execute(
                "UPDATE licenses SET name = ?, type = ?, total = ?, price = ?, expires = ? WHERE id = ?",
                (*record, license_id),
            )
            if not cursor.rowcount:
                return jsonify(error="License not found"), 404
            audit(connection, "update", "license", license_id)
            result = dict(connection.execute("SELECT * FROM licenses WHERE id = ?", (license_id,)).fetchone())
        return jsonify(license=result)

    @app.delete("/api/licenses/<int:license_id>")
    @require_auth(admin=True)
    def delete_license(license_id):
        with transaction() as connection:
            cursor = connection.execute("DELETE FROM licenses WHERE id = ?", (license_id,))
            if not cursor.rowcount:
                return jsonify(error="License not found"), 404
            audit(connection, "delete", "license", license_id)
        return "", 204

    @app.get("/api/installations")
    @require_auth()
    def list_installations():
        return jsonify(installs=rows("SELECT * FROM installations ORDER BY id"))

    @app.post("/api/installations")
    @require_auth(admin=True)
    def create_installation():
        record = installation_record(json_object())
        with transaction() as connection:
            if not connection.execute("SELECT 1 FROM licenses WHERE id = ?", (record[0],)).fetchone():
                return jsonify(error="License not found"), 404
            cursor = connection.execute("INSERT INTO installations(lic, room, count) VALUES(?, ?, ?)", record)
            install_id = cursor.lastrowid
            audit(connection, "create", "installation", install_id)
            result = dict(connection.execute("SELECT * FROM installations WHERE id = ?", (install_id,)).fetchone())
        return jsonify(install=result), 201

    @app.put("/api/installations/<int:install_id>")
    @require_auth(admin=True)
    def update_installation(install_id):
        record = installation_record(json_object())
        with transaction() as connection:
            if not connection.execute("SELECT 1 FROM licenses WHERE id = ?", (record[0],)).fetchone():
                return jsonify(error="License not found"), 404
            cursor = connection.execute("UPDATE installations SET lic = ?, room = ?, count = ? WHERE id = ?", (*record, install_id))
            if not cursor.rowcount:
                return jsonify(error="Installation not found"), 404
            audit(connection, "update", "installation", install_id)
            result = dict(connection.execute("SELECT * FROM installations WHERE id = ?", (install_id,)).fetchone())
        return jsonify(install=result)

    @app.delete("/api/installations/<int:install_id>")
    @require_auth(admin=True)
    def delete_installation(install_id):
        with transaction() as connection:
            cursor = connection.execute("DELETE FROM installations WHERE id = ?", (install_id,))
            if not cursor.rowcount:
                return jsonify(error="Installation not found"), 404
            audit(connection, "delete", "installation", install_id)
        return "", 204

    @app.put("/api/settings")
    @require_auth(admin=True)
    def update_settings():
        data = json_object()
        warn_days = integer(data.get("warnDays"), "Warning days", 1, 3650)
        budget_months = integer(data.get("budgetMonths"), "Budget months", 1, 60)
        with transaction() as connection:
            connection.execute("UPDATE settings SET warn_days = ?, budget_months = ? WHERE id = 1", (warn_days, budget_months))
            audit(connection, "update", "settings", 1)
        return jsonify(warnDays=warn_days, budgetMonths=budget_months)

    @app.get("/api/users/<int:user_id>")
    @require_auth(admin=True)
    def get_user(user_id):
        user = get_db().execute("SELECT id, name, login, role FROM users WHERE id = ?", (user_id,)).fetchone()
        if user is None:
            return jsonify(error="User not found"), 404
        return jsonify(user=dict(user))

    @app.get("/api/audit")
    @require_auth(admin=True)
    def get_audit():
        return jsonify(events=rows("SELECT * FROM audit_log ORDER BY id DESC LIMIT 200"))

    return app


def main():
    database = Path(os.environ.get("APP_DATABASE", str(ROOT / "instance" / "licenses.sqlite3")))
    needs_admin = True
    if database.exists():
        with sqlite3.connect(database) as connection:
            try:
                needs_admin = connection.execute("SELECT 1 FROM users WHERE role = 'admin' LIMIT 1").fetchone() is None
            except sqlite3.OperationalError:
                needs_admin = True
    password = os.environ.get("APP_ADMIN_PASSWORD")
    if needs_admin and not password:
        print("First launch: create the admin password (10+ characters, upper/lowercase and a digit).")
        while True:
            try:
                candidate = getpass.getpass("Admin password: ")
                validate_password(candidate)
                if candidate != getpass.getpass("Repeat password: "):
                    print("Passwords do not match.")
                    continue
                password = candidate
                break
            except ValidationError as error:
                print(error)
            except (EOFError, KeyboardInterrupt):
                raise SystemExit("Set APP_ADMIN_PASSWORD for a non-interactive first launch.")
    application = create_app({"ADMIN_PASSWORD": password})
    port = int(os.environ.get("APP_PORT", "5000"))
    print(f"License inventory: http://127.0.0.1:{port} (login: admin)")
    application.run(host="127.0.0.1", port=port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
