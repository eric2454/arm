"""Lab 8 security scenarios against a local, disposable server only."""

import json
import sqlite3
from contextlib import closing

import pytest

from conftest import ADMIN_PASSWORD, USER_PASSWORD


pytestmark = pytest.mark.security


@pytest.mark.parametrize("password", ["", "1234", "longpasswordwithoutdigits"])
def test_registration_rejects_empty_or_weak_password(http, password):
    response = http("POST", "/api/auth/register", json={"name": "Reader", "login": "reader", "password": password})
    assert response.status_code == 400
    assert "token" not in response.json()


def test_wrong_login_cannot_authenticate(http):
    response = http("POST", "/api/auth/login", json={"login": "no-such-user", "password": ADMIN_PASSWORD})
    assert response.status_code == 401
    assert "token" not in response.json()


def test_empty_login_password_cannot_authenticate(http):
    response = http("POST", "/api/auth/login", json={"login": "admin", "password": ""})
    assert response.status_code in (400, 401)
    assert "token" not in response.json()


def test_protected_resource_rejects_unauthorized_request(http):
    response = http("GET", "/api/state")
    assert response.status_code == 401
    assert "licenses" not in response.json()


def test_forged_bearer_token_is_rejected(http):
    response = http("GET", "/api/state", "forged-token")
    assert response.status_code == 401


def test_normal_user_cannot_perform_admin_action(http, user_token, license_data):
    before = http("GET", "/api/licenses", user_token).json()["licenses"]
    response = http("POST", "/api/licenses", user_token, json=license_data)
    assert response.status_code == 403
    assert http("GET", "/api/licenses", user_token).json()["licenses"] == before


def test_normal_user_can_read_shared_inventory(http, user_token):
    response = http("GET", "/api/state", user_token)
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "user"
    assert len(response.json()["licenses"]) == 4


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [("DELETE", "/api/licenses/1", None),
     ("PUT", "/api/settings", {"warnDays": 1, "budgetMonths": 1}),
     ("POST", "/api/installations", {"lic": 1, "room": "No access", "count": 1}),
     ("GET", "/api/users/1", None),
     ("GET", "/api/audit", None)],
)
def test_read_only_role_cannot_use_other_admin_endpoints(http, user_token, method, path, payload):
    response = http(method, path, user_token, **({"json": payload} if payload is not None else {}))
    assert response.status_code == 403


def test_registration_cannot_assign_admin_role(http):
    response = http(
        "POST", "/api/auth/register",
        json={"name": "Reader", "login": "reader", "password": USER_PASSWORD, "role": "admin"},
    )
    assert response.status_code in (400, 201)
    if response.status_code == 201:
        assert response.json()["user"]["role"] == "user"


def test_malformed_json_returns_400(http, admin_token):
    response = http("POST", "/api/licenses", admin_token, data='{"name":', headers={"Content-Type": "application/json"})
    assert response.status_code == 400
    assert set(response.json()) == {"error"}


@pytest.mark.parametrize("payload", [{}, [], None, "text"])
def test_empty_or_non_object_json_returns_400(http, admin_token, payload):
    response = http(
        "POST", "/api/licenses", admin_token,
        data=json.dumps(payload), headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 400
    assert "error" in response.json()


@pytest.mark.parametrize(
    ("field", "value"),
    [("total", 0), ("total", -1), ("total", 1.5), ("total", True),
     ("price", -1), ("price", True), ("price", 10**300),
     ("total", 9007199254740992), ("expires", "2030-02-31"), ("type", "unknown")],
)
def test_invalid_license_values_return_400_without_write(http, admin_token, license_data, field, value):
    before = http("GET", "/api/licenses", admin_token).json()["licenses"]
    response = http("POST", "/api/licenses", admin_token, json={**license_data, field: value})
    assert response.status_code == 400
    assert http("GET", "/api/licenses", admin_token).json()["licenses"] == before


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity"])
def test_non_finite_json_price_is_rejected(http, admin_token, value):
    payload = '{"name":"Nonfinite","type":"Бессрочная","total":1,"price":' + value + ',"expires":""}'
    response = http("POST", "/api/licenses", admin_token, data=payload.encode("utf-8"), headers={"Content-Type": "application/json"})
    assert response.status_code == 400


def test_sql_injection_login_does_not_bypass_authentication(http):
    response = http("POST", "/api/auth/login", json={"login": "admin' OR 1=1 --", "password": ADMIN_PASSWORD})
    assert response.status_code in (400, 401)
    assert "token" not in response.json()


def test_logout_revokes_bearer_token(http, admin_token):
    assert http("POST", "/api/auth/logout", admin_token).status_code == 204
    assert http("GET", "/api/state", admin_token).status_code == 401


def test_expired_session_is_rejected(http, admin_token, app):
    with closing(sqlite3.connect(app.config["DATABASE"])) as database:
        database.execute("UPDATE sessions SET expires_at = ?", (0,))
        database.commit()
    assert http("GET", "/api/state", admin_token).status_code == 401


def test_api_responses_and_logs_do_not_expose_secrets(http, admin_token, caplog):
    state = http("GET", "/api/state", admin_token)
    failure = http("POST", "/api/auth/login", json={"login": "admin", "password": "DoNotLogThisPassword42"})
    combined = state.text + failure.text + caplog.text
    for secret in (ADMIN_PASSWORD, "DoNotLogThisPassword42", admin_token, "password_hash", "Traceback", "sqlite3."):
        assert secret not in combined


@pytest.mark.parametrize("path", ["/app.py", "/requirements.txt", "/README.md", "/instance/licenses.sqlite3"])
def test_server_does_not_serve_source_or_database_files(http, path):
    assert http("GET", path).status_code == 404
