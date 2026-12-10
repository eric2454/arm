"""Lab 8: UI contract -> HTTP API -> real SQLite integration."""

import sqlite3
from contextlib import closing

import pytest


pytestmark = pytest.mark.integration


def test_health(http):
    response = http("GET", "/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_get_state_contains_seeded_licenses_and_installations(http, admin_token):
    response = http("GET", "/api/state", admin_token)
    assert response.status_code == 200
    state = response.json()
    assert state["user"]["role"] == "admin"
    assert len(state["licenses"]) == 4
    assert len(state["installs"]) == 6
    assert state["warnDays"] == 60
    assert state["budgetMonths"] == 12


def test_get_license_list(http, admin_token):
    response = http("GET", "/api/licenses", admin_token)
    assert response.status_code == 200
    assert any(item["name"] == "MATLAB" for item in response.json()["licenses"])


def test_post_license_persists_and_can_be_read(http, admin_token, license_data, app):
    response = http("POST", "/api/licenses", admin_token, json=license_data)
    assert response.status_code == 201
    record = response.json()["license"]
    assert all(record[key] == value for key, value in license_data.items())
    read = http("GET", f"/api/licenses/{record['id']}", admin_token)
    assert read.status_code == 200
    assert read.json()["license"] == record
    with closing(sqlite3.connect(app.config["DATABASE"])) as connection:
        saved = connection.execute("SELECT name FROM licenses WHERE id = ?", (record["id"],)).fetchone()
    assert saved == (license_data["name"],)


def test_put_license_updates_existing_row(http, admin_token, license_data):
    created = http("POST", "/api/licenses", admin_token, json=license_data).json()["license"]
    changed = {**license_data, "name": "Updated Lab 8 Software", "total": 8, "price": 0}
    response = http("PUT", f"/api/licenses/{created['id']}", admin_token, json=changed)
    assert response.status_code == 200
    assert response.json()["license"]["name"] == changed["name"]
    assert response.json()["license"]["total"] == 8
    assert response.json()["license"]["price"] == 0
    read = http("GET", f"/api/licenses/{created['id']}", admin_token)
    assert read.json()["license"] == response.json()["license"]


def test_delete_license_cascades_its_installations(http, admin_token, license_data):
    created = http("POST", "/api/licenses", admin_token, json=license_data).json()["license"]
    install = http(
        "POST", "/api/installations", admin_token,
        json={"lic": created["id"], "room": "Lab 8", "count": 2},
    )
    assert install.status_code == 201
    response = http("DELETE", f"/api/licenses/{created['id']}", admin_token)
    assert response.status_code == 204
    assert not response.content
    assert http("GET", f"/api/licenses/{created['id']}", admin_token).status_code == 404
    remaining = http("GET", "/api/installations", admin_token).json()["installs"]
    assert all(item["lic"] != created["id"] for item in remaining)


def test_create_and_delete_installation(http, admin_token):
    response = http("POST", "/api/installations", admin_token, json={"lic": 1, "room": "888", "count": 1})
    assert response.status_code == 201
    record = response.json()["install"]
    assert record["room"] == "888"
    removed = http("DELETE", f"/api/installations/{record['id']}", admin_token)
    assert removed.status_code == 204
    state = http("GET", "/api/state", admin_token).json()
    assert all(item["id"] != record["id"] for item in state["installs"])


def test_missing_license_returns_json_404(http, admin_token):
    response = http("GET", "/api/licenses/999999", admin_token)
    assert response.status_code == 404
    assert isinstance(response.json()["error"], str)


def test_missing_user_returns_404(http, admin_token):
    response = http("GET", "/api/users/999999", admin_token)
    assert response.status_code == 404
    assert "error" in response.json()


def test_settings_persist_in_next_state_response(http, admin_token):
    response = http("PUT", "/api/settings", admin_token, json={"warnDays": 90, "budgetMonths": 24})
    assert response.status_code == 200
    state = http("GET", "/api/state", admin_token).json()
    assert (state["warnDays"], state["budgetMonths"]) == (90, 24)


def test_perpetual_license_accepts_zero_price_and_minimum_quantity(http, admin_token, license_data):
    payload = {**license_data, "type": "Бессрочная", "expires": "", "total": 1, "price": 0}
    response = http("POST", "/api/licenses", admin_token, json=payload)
    assert response.status_code == 201
    assert response.json()["license"]["expires"] == ""


def test_installation_with_missing_license_is_rejected_without_write(http, admin_token):
    before = http("GET", "/api/installations", admin_token).json()["installs"]
    response = http("POST", "/api/installations", admin_token, json={"lic": 999999, "room": "999", "count": 1})
    assert response.status_code in (400, 404)
    assert "error" in response.json()
    assert http("GET", "/api/installations", admin_token).json()["installs"] == before
