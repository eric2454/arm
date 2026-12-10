"""Read-only project diagnostics and the evidence produced by its test tools."""

from datetime import datetime, timezone
import json
from pathlib import Path
import re
from xml.parsers import expat

from .validation import ValidationError, installation_record, integer, license_record


MAX_REPORT_BYTES = 10 * 1024 * 1024


def _read(path):
    """Read only the known report paths passed by the application, with a size cap."""
    try:
        if path.stat().st_size > MAX_REPORT_BYTES:
            return None
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        return None


def _json(path):
    source = _read(path)
    if source is None:
        return None
    try:
        return json.loads(source, parse_constant=lambda _value: None)
    except (ValueError, RecursionError):
        return None


def _xml_elements(path):
    """Parse generated JUnit/coverage XML while refusing DTD and entity content."""
    source = _read(path)
    if source is None:
        return None
    parser = expat.ParserCreate()
    elements = []

    def reject_entities(*_args):
        raise ValueError("Report XML must not contain a DTD or entities")

    parser.StartDoctypeDeclHandler = reject_entities
    parser.EntityDeclHandler = reject_entities
    parser.ExternalEntityRefHandler = lambda *_args: 0
    parser.StartElementHandler = lambda name, attrs: elements.append(("start", name, attrs))
    parser.EndElementHandler = lambda name: elements.append(("end", name, {}))
    try:
        parser.Parse(source, True)
    except (expat.ExpatError, ValueError, RecursionError):
        return None
    return elements


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if value != value or value in (float("inf"), -float("inf")):
        return None
    return value


def _sanitize(value, depth=0):
    if depth > 12:
        return None
    if isinstance(value, dict):
        return {key: _sanitize(item, depth + 1) for key, item in value.items()
                if not any(secret in key.lower() for secret in ("password", "token", "hash", "authorization"))}
    if isinstance(value, list):
        return [_sanitize(item, depth + 1) for item in value[:200]]
    if isinstance(value, str):
        return re.sub(r"Bearer\s+\S+", "Bearer [redacted]", value, flags=re.IGNORECASE)
    return value


def saved_results(reports_directory):
    """Return recorded results, distinguishing missing/invalid reports from success."""
    folder = Path(reports_directory)
    junit = _xml_elements(folder / "junit.xml")
    cases = []
    in_case = False
    if junit:
        for event, name, _attrs in junit:
            if event == "start" and name == "testcase":
                cases.append("passed")
                in_case = True
            elif event == "end" and name == "testcase":
                in_case = False
            elif event == "start" and in_case and name in ("failure", "error", "skipped"):
                cases[-1] = "skipped" if name == "skipped" else "failed"
    tests = None
    if cases:
        tests = {"total": len(cases), "passed": cases.count("passed"), "failed": cases.count("failed"),
                 "skipped": cases.count("skipped"), "coveragePercent": None}
        coverage = _xml_elements(folder / "coverage.xml")
        for event, name, attrs in coverage or []:
            if event == "start" and name == "coverage":
                try:
                    percentage = float(attrs["line-rate"]) * 100
                    tests["coveragePercent"] = round(percentage, 2) if 0 <= percentage <= 100 else None
                except (KeyError, ValueError, OverflowError):
                    pass
                break
    bandit = _json(folder / "bandit.json")
    security = None
    if isinstance(bandit, dict) and isinstance(bandit.get("results"), list):
        security = {"findings": len(bandit["results"]) if not bandit.get("errors") else None}
    summary = _json(folder / "load" / "summary.json")
    load = None
    if isinstance(summary, dict) and isinstance(summary.get("runs"), list):
        runs = []
        for run in summary["runs"][:20]:
            if not isinstance(run, dict) or not run.get("data_available"):
                continue
            fields = {"users": "users", "durationSeconds": "duration_seconds", "requests": "requests",
                      "failures": "failures", "meanMs": "mean_response_ms", "p95Ms": "p95_response_ms",
                      "rps": "requests_per_second", "cpuMean": "server_cpu_mean_percent", "ramPeak": "server_rss_peak_mib"}
            row = {name: _number(run.get(source)) for name, source in fields.items()}
            row["status"] = "completed" if run.get("status") == "completed" else "failed"
            runs.append(row)
        requests = sum(row["requests"] or 0 for row in runs)
        failures = sum(row["failures"] or 0 for row in runs)
        load = {"runs": runs, "completedCount": sum(row["status"] == "completed" for row in runs),
                "totalRequests": requests if runs else None,
                "errorPercent": round(failures / requests * 100, 4) if requests else None}
    observations = _json(folder / "api-results.json")
    api = []
    if isinstance(observations, list):
        for record in observations[-200:]:
            if not isinstance(record, dict) or record.get("path") == "/api/quality":
                continue  # Avoid recursively embedding a previous quality screen in its evidence.
            api.append(_sanitize({field: record.get(field) for field in
                                  ("method", "path", "status", "conclusion", "response")}))
    return {"tests": tests, "security": security, "load": load, "api": api}


def project_snapshot(connection, user, reports_directory):
    """Inspect the same working database as the inventory pages, without modifying it."""
    connection.execute("BEGIN")
    try:
        licenses = [dict(row) for row in connection.execute("SELECT * FROM licenses ORDER BY id")]
        installs = [dict(row) for row in connection.execute("SELECT * FROM installations ORDER BY id")]
        settings = connection.execute("SELECT * FROM settings WHERE id = 1").fetchone()
        counts = {"licenses": len(licenses), "installs": len(installs)}
        if user["role"] == "admin":
            counts["users"] = connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        checks = []

        def check(identifier, label, valid, detail):
            checks.append({"id": identifier, "label": label,
                           "status": "passed" if valid else "failed", "detail": detail})

        integrity = [row[0] for row in connection.execute("PRAGMA integrity_check")]
        check("sqlite_integrity", "Целостность рабочей базы", integrity == ["ok"],
              "SQLite: ok" if integrity == ["ok"] else "SQLite обнаружил нарушение целостности")
        foreign_keys = connection.execute("PRAGMA foreign_key_check").fetchall()
        check("foreign_keys", "Связи лицензий и установок", not foreign_keys,
              f"Нарушений внешних ключей: {len(foreign_keys)}")
        invalid_licenses = 0
        for record in licenses:
            try:
                integer(record["id"], "License ID")
                license_record(record)
            except (ValidationError, TypeError, ValueError, OverflowError):
                invalid_licenses += 1
        check("license_data", "Данные лицензий проекта", invalid_licenses == 0,
              f"Проверено лицензий: {len(licenses)}; ошибок: {invalid_licenses}")
        known_ids = {record["id"] for record in licenses}
        invalid_installs = 0
        for record in installs:
            try:
                integer(record["id"], "Installation ID")
                installation_record(record)
                if record["lic"] not in known_ids:
                    invalid_installs += 1
            except (ValidationError, TypeError, ValueError, OverflowError):
                invalid_installs += 1
        check("installation_data", "Установки по аудиториям", invalid_installs == 0,
              f"Проверено установок: {len(installs)}; ошибок: {invalid_installs}")
        settings_valid = settings is not None
        if settings_valid:
            try:
                integer(settings["warn_days"], "Warning days", 1, 3650)
                integer(settings["budget_months"], "Budget months", 1, 60)
            except ValidationError:
                settings_valid = False
        check("settings", "Настройки предупреждений и бюджета", settings_valid,
              "Параметры проекта допустимы" if settings_valid else "Параметры проекта повреждены")
        check("session_role", "Сессия и права пользователя", user["role"] in ("admin", "user"),
              "Роль: " + user["role"])
        audit = []
        if user["role"] == "admin":
            audit = [dict(row) for row in connection.execute(
                "SELECT audit_log.id, action, resource, resource_id, created_at, users.login "
                "FROM audit_log LEFT JOIN users ON users.id = audit_log.user_id "
                "ORDER BY audit_log.id DESC LIMIT 50"
            )]
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    return {"source": "project", "checkedAt": datetime.now(timezone.utc).isoformat(),
            "counts": counts, "checks": checks, "saved": saved_results(reports_directory), "audit": audit}
