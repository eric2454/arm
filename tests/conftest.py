"""Real HTTP fixtures; every database and HTTP server is isolated per test."""

import json
import threading
from pathlib import Path

import pytest
import requests
from werkzeug.serving import make_server

from app import create_app


ADMIN_PASSWORD = "Lab8AdminSecure42"
USER_PASSWORD = "Lab8ReaderSecure42"
_evidence = []


def sanitize(value):
    """Evidence must never contain bearer tokens or password material."""
    if isinstance(value, dict):
        return {
            key: sanitize(item)
            for key, item in value.items()
            if not any(secret in key.lower() for secret in ("password", "token", "hash", "pass"))
        }
    if isinstance(value, list):
        return [sanitize(item) for item in value]
    return value


@pytest.fixture
def app(tmp_path):
    return create_app(
        {
            "TESTING": True,
            "DATABASE": str(tmp_path / "lab8.sqlite3"),
            "ADMIN_PASSWORD": ADMIN_PASSWORD,
            "SEED_DEMO": True,
        }
    )


@pytest.fixture
def http(app, request):
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    session = requests.Session()
    base_url = f"http://127.0.0.1:{server.server_port}"

    def send(method, path, token=None, **kwargs):
        headers = dict(kwargs.pop("headers", {}))
        if token:
            headers["Authorization"] = f"Bearer {token}"
        response = session.request(method, base_url + path, headers=headers, timeout=10, **kwargs)
        try:
            body = response.json()
        except requests.exceptions.JSONDecodeError:
            body = "" if response.status_code == 204 else response.text[:200]
        _evidence.append(
            {
                "test": request.node.nodeid,
                "method": method,
                "path": path,
                "status": response.status_code,
                "response": sanitize(body),
            }
        )
        return response

    yield send
    session.close()
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


@pytest.fixture
def admin_token(http):
    response = http("POST", "/api/auth/login", json={"login": "admin", "password": ADMIN_PASSWORD})
    assert response.status_code == 200, response.text
    return response.json()["token"]


@pytest.fixture
def user_token(http):
    response = http(
        "POST",
        "/api/auth/register",
        json={"name": "Lab 8 reader", "login": "reader", "password": USER_PASSWORD},
    )
    assert response.status_code == 201, response.text
    assert response.json()["user"]["role"] == "user"
    return response.json()["token"]


@pytest.fixture
def license_data():
    return {
        "name": "Lab 8 Test Software",
        "type": "Подписка",
        "total": 5,
        "price": 12000,
        "expires": "2030-12-31",
    }


def pytest_runtest_logreport(report):
    if report.when == "call":
        for item in _evidence:
            if item["test"] == report.nodeid:
                item["conclusion"] = report.outcome


def pytest_sessionfinish(session, exitstatus):
    report_dir = Path(session.config.rootpath) / "reports"
    report_dir.mkdir(exist_ok=True)
    (report_dir / "api-results.json").write_text(
        json.dumps(_evidence, ensure_ascii=False, indent=2), encoding="utf-8"
    )
