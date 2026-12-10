"""The quality screen reads this project's working data and its actual evidence."""

from contextlib import closing
import json
import sqlite3

import pytest


pytestmark = pytest.mark.integration


def test_quality_requires_authentication(http):
    assert http("GET", "/api/quality").status_code == 401


def test_quality_uses_current_inventory_and_its_audit(app, http, admin_token, license_data):
    before = http("GET", "/api/quality", admin_token).json()
    created = http("POST", "/api/licenses", admin_token, json=license_data).json()["license"]
    after = http("GET", "/api/quality", admin_token).json()
    assert after["source"] == "project"
    assert after["counts"]["licenses"] == before["counts"]["licenses"] + 1
    assert all(check["status"] == "passed" for check in after["checks"])
    assert any(event["resource_id"] == created["id"] and event["action"] == "create" for event in after["audit"])
    assert after["counts"]["installs"] == 6
    assert after["counts"]["users"] == 1


def test_quality_viewer_sees_inventory_but_not_user_counts_or_audit(http, user_token):
    result = http("GET", "/api/quality", user_token)
    assert result.status_code == 200
    data = result.json()
    assert data["counts"] == {"licenses": 4, "installs": 6}
    assert data["audit"] == []
    assert next(check for check in data["checks"] if check["id"] == "session_role")["detail"] == "Роль: user"


def test_quality_reports_orphans_from_the_actual_database(app, http, admin_token):
    with closing(sqlite3.connect(app.config["DATABASE"])) as database:
        database.execute("PRAGMA foreign_keys = OFF")
        database.execute("INSERT INTO installations(lic,room,count) VALUES(?,?,?)", (999999, "Broken link", 1))
        database.commit()
    data = http("GET", "/api/quality", admin_token).json()
    statuses = {check["id"]: check["status"] for check in data["checks"]}
    assert statuses["foreign_keys"] == "failed"
    assert statuses["installation_data"] == "failed"
    assert data["counts"]["installs"] == 7


def test_quality_read_does_not_change_inventory_settings_or_audit(app, http, admin_token):
    def snapshot():
        with closing(sqlite3.connect(app.config["DATABASE"])) as database:
            return {table: database.execute("SELECT * FROM " + table).fetchall()
                    for table in ("licenses", "installations", "settings", "audit_log", "users", "sessions")}

    before = snapshot()
    assert http("GET", "/api/quality", admin_token).status_code == 200
    assert snapshot() == before


def test_quality_absent_or_malformed_saved_evidence_is_not_claimed_as_success(app, tmp_path, http, admin_token):
    reports = tmp_path / "reports"
    reports.mkdir()
    app.config["REPORTS_DIR"] = reports
    (reports / "junit.xml").write_text("<not closed", encoding="utf-8")
    (reports / "bandit.json").write_text("{not json", encoding="utf-8")
    result = http("GET", "/api/quality", admin_token).json()
    assert result["saved"] == {"tests": None, "security": None, "load": None, "api": []}
    assert all(check["status"] == "passed" for check in result["checks"])


def test_quality_saved_results_are_real_and_credentials_are_removed(app, tmp_path, http, admin_token):
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "load").mkdir()
    app.config["REPORTS_DIR"] = reports
    (reports / "junit.xml").write_text(
        '<testsuites><testsuite><testcase name="good"/><testcase name="bad"><failure/></testcase>'
        '<testcase name="skip"><skipped/></testcase></testsuite></testsuites>', encoding="utf-8")
    (reports / "coverage.xml").write_text('<coverage line-rate="0.75"/>', encoding="utf-8")
    (reports / "bandit.json").write_text(json.dumps({"results": [{"issue_severity": "LOW"}], "errors": []}), encoding="utf-8")
    (reports / "api-results.json").write_text(json.dumps([
        {"method": "POST", "path": "/api/auth/login", "status": 200, "conclusion": "passed",
         "response": {"token": "private-token", "user": {"password_hash": "private-hash", "name": "reader"}}},
        {"method": "GET", "path": "/api/quality", "response": {"self": "must not be nested"}},
    ]), encoding="utf-8")
    (reports / "load" / "summary.json").write_text(json.dumps({"runs": [
        {"users": 5, "duration_seconds": 60, "requests": 100, "failures": 2, "data_available": True,
         "mean_response_ms": 8, "p95_response_ms": 15, "requests_per_second": 1.7,
         "server_cpu_mean_percent": 4, "server_rss_peak_mib": 50, "status": "completed"}
    ]}), encoding="utf-8")
    response = http("GET", "/api/quality", admin_token)
    saved = response.json()["saved"]
    assert saved["tests"] == {"total": 3, "passed": 1, "failed": 1, "skipped": 1, "coveragePercent": 75}
    assert saved["security"]["findings"] == 1
    assert saved["load"]["totalRequests"] == 100
    assert saved["load"]["errorPercent"] == 2
    assert saved["load"]["runs"][0]["meanMs"] == 8
    assert len(saved["api"]) == 1
    assert "private-token" not in response.text and "private-hash" not in response.text


def test_quality_rejects_report_xml_with_entities(app, tmp_path, http, admin_token):
    reports = tmp_path / "reports"
    reports.mkdir()
    app.config["REPORTS_DIR"] = reports
    (reports / "junit.xml").write_text(
        '<!DOCTYPE testsuites [<!ENTITY fake "fake result">]><testsuites><testcase name="&fake;"/></testsuites>',
        encoding="utf-8")
    assert http("GET", "/api/quality", admin_token).json()["saved"]["tests"] is None


def test_only_the_report_allows_same_origin_embedding(http):
    report = http("GET", "/lab8-report.html")
    assert report.status_code == 200
    assert report.headers["X-Frame-Options"] == "SAMEORIGIN"
    assert "frame-ancestors 'self'" in report.headers["Content-Security-Policy"]
    main = http("GET", "/")
    assert main.headers["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in main.headers["Content-Security-Policy"]
    assert http("GET", "/backend/quality.py").status_code == 404
