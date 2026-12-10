"""Create a self-contained Lab 8 report using only recorded verification results."""

from __future__ import annotations

import argparse
import base64
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import html
from importlib import metadata
import json
from pathlib import Path
import platform
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
CLIENT_DATE = "19.11.2026"
GROUPS = {"test_api": "HTTP / интеграция", "test_database": "База данных", "test_security": "Безопасность", "test_quality": "Контроль текущего проекта"}


def escape(value):
    return html.escape(str(value), quote=True)


def read_json(path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def local_now():
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("Asia/Oral"))
    except (ImportError, KeyError):
        return datetime.now(timezone(timedelta(hours=5), name="Asia/Oral"))


def redact(value):
    """Avoid putting credentials into a report even if an evidence file contains them."""
    if isinstance(value, dict):
        return {key: redact(item) for key, item in value.items()
                if not any(part in key.lower() for part in ("password", "token", "authorization", "hash"))}
    if isinstance(value, list):
        return [redact(item) for item in value]
    if isinstance(value, str):
        return re.sub(r"Bearer\s+\S+", "Bearer [redacted]", value, flags=re.IGNORECASE)
    return value


def badge(status):
    translations = {"passed": "пройдено", "failed": "ошибка", "error": "ошибка",
                    "skipped": "пропущено", "pending": "нет результата", "completed": "завершено"}
    color = "ok" if status in {"passed", "completed"} else "bad" if status in {"failed", "error"} else "pending"
    return f'<span class="tag {color}">{escape(translations.get(status, status))}</span>'


def table(headers, rows):
    if not rows:
        return '<p class="pending-text">Нет сохранённых данных.</p>'
    return '<div class="scroll"><table><thead><tr>' + ''.join(f'<th>{escape(title)}</th>' for title in headers) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{cell}</td>' for cell in row) + '</tr>' for row in rows) + '</tbody></table></div>'


def image_file(path, caption, style=""):
    if not path.exists():
        return f'<p class="pending-text">{escape(caption)}: файл пока отсутствует.</p>'
    mime = "image/svg+xml" if path.suffix.lower() == ".svg" else "image/png"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f'<figure style="{escape(style)}"><img src="data:{mime};base64,{encoded}" alt="{escape(caption)}"><figcaption>{escape(caption)}</figcaption></figure>'


def parse_junit(path):
    if not path.exists():
        return []
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return []
    results = []
    for case in root.iter("testcase"):
        status = "error" if case.find("error") is not None else "failed" if case.find("failure") is not None else "skipped" if case.find("skipped") is not None else "passed"
        classname = case.get("classname", "")
        category = next((name for key, name in GROUPS.items() if key in classname), "Другие")
        problem = next((case.find(tag) for tag in ("error", "failure", "skipped") if case.find(tag) is not None), None)
        results.append({"name": case.get("name", ""), "class": classname, "category": category,
                        "status": status, "time": float(case.get("time", "0")),
                        "message": problem.get("message", "") if problem is not None else ""})
    return results


def coverage_percent(path):
    if not path.exists():
        return None
    try:
        rate = ET.parse(path).getroot().get('line-rate')
        return round(float(rate) * 100, 2) if rate is not None else None
    except (OSError, ET.ParseError, ValueError):
        return None


def emit_ui_results(tests, bandit, load, coverage, destination):
    counts = Counter(case['status'] for case in tests)
    if isinstance(bandit, dict):
        totals = bandit.get('metrics', {}).get('_totals', {})
        severities = {severity.lower(): totals.get(f'SEVERITY.{severity}', sum(1 for item in bandit.get('results', []) if item.get('issue_severity') == severity)) for severity in ('HIGH', 'MEDIUM', 'LOW')}
        findings = sum(severities.values())
    else:
        severities, findings = {}, None
    runs = load.get('runs', []) if isinstance(load, dict) else []
    measured = [run for run in runs if run.get('data_available')]
    requests = sum(run.get('requests', 0) for run in measured)
    failures = sum(run.get('failures', 0) for run in measured)
    payload = {
        'generatedAt': local_now().isoformat(),
        'tests': {'total': len(tests) if tests else None,
                  'passed': counts['passed'] if tests else None,
                  'failed': counts['failed'] + counts['error'] if tests else None,
                  'skipped': counts['skipped'] if tests else None,
                  'coveragePercent': coverage},
        'security': {'findings': findings, **severities},
        'load': {'completedCount': sum(run.get('status') == 'completed' for run in measured),
                 'totalRequests': requests if measured else None,
                 'errorPercent': round(100 * failures / requests, 4) if requests else None},
    }
    serialized = json.dumps(payload, ensure_ascii=False, indent=2).replace('<', '\\u003c')
    destination.write_text('// Generated from recorded Lab 8 checks. Rebuild with scripts/build_lab_report.py.\nwindow.LAB8_RESULTS = ' + serialized + ';\n', encoding='utf-8')


def test_status(tests, name):
    selected = [case for case in tests if case["name"].split("[")[0] == name]
    if not selected:
        return "pending"
    if any(case["status"] in {"failed", "error"} for case in selected):
        return "failed"
    return "passed" if all(case["status"] == "passed" for case in selected) else "skipped"


def pytest_section(tests, reports):
    counts = Counter(case["status"] for case in tests)
    categories = []
    for category in list(GROUPS.values()) + ["Другие"]:
        cases = [case for case in tests if case["category"] == category]
        if cases:
            category_counts = Counter(case["status"] for case in cases)
            categories.append([escape(category), str(len(cases)), str(category_counts["passed"]),
                               str(category_counts["failed"] + category_counts["error"]), str(category_counts["skipped"])])
    if tests:
        intro = f'<p>JUnit содержит <b>{len(tests)}</b> выполненных тестовых случаев: <b>{counts["passed"]}</b> пройдено, <b>{counts["failed"] + counts["error"]}</b> с ошибкой, <b>{counts["skipped"]}</b> пропущено. Параметризованные случаи считаются отдельно; категории ниже разделены по исходным файлам.</p>'
    else:
        intro = '<p class="pending-text">JUnit ещё не создан или не прочитан. Число успешных тестов не заявляется.</p>'
    coverage = coverage_percent(reports / 'coverage.xml')
    if coverage is not None:
        intro += f'<p>Покрытие строк серверного кода по фактическому coverage.xml: <b>{coverage:g}%</b>. Покрытие строк не является проверкой всех возможных состояний.</p>'
    details = table(["Тест", "Категория", "Результат", "Секунды"], [
        [f'<code>{escape(case["name"])}</code>' + (f'<p>{escape(case["message"])}</p>' if case["message"] else ''),
         escape(case["category"]), badge(case["status"]), f'{case["time"]:.3f}'] for case in tests])
    return intro + table(["Группа", "Всего", "Пройдено", "Ошибки", "Пропущено"], categories) + f'<details><summary>Все тестовые случаи из JUnit</summary>{details}</details>' + image_file(reports / "tests-screenshot.png", "Скриншот фактического отчёта pytest")


def api_section(evidence):
    if not isinstance(evidence, list) or not evidence:
        return '<p class="pending-text">Файл api-results.json пока отсутствует. HTTP-результаты не заявляются.</p>'
    grouped = defaultdict(list)
    for record in evidence:
        grouped[str(record.get("test", "Неизвестный тест"))].append(record)
    blocks = []
    for test, records in grouped.items():
        rows = []
        for record in records:
            body = json.dumps(redact(record.get("response")), ensure_ascii=False, indent=2)
            rows.append([f'<code>{escape(record.get("method", ""))}</code>',
                         f'<code>{escape(record.get("path", ""))}</code>', str(record.get("status", "—")),
                         '<pre>' + escape(body) + '</pre>', badge(record.get("conclusion", "pending"))])
        codes = ', '.join(str(code) for code in sorted({record.get("status", 0) for record in records}))
        label = test.split("::")[-1]
        blocks.append(f'<details><summary><code>{escape(label)}</code> · {len(records)} запросов · HTTP {escape(codes)}</summary>{table(["Метод", "Маршрут", "HTTP", "Ответ без секретов", "Тест"], rows)}</details>')
    counts = Counter(str(record.get("status", "—")) for record in evidence)
    intro = f'<p>Сохранено <b>{len(evidence)}</b> реальных HTTP-запросов в <b>{len(grouped)}</b> тестах. Статусы: ' + ', '.join(f'{escape(code)} — {count}' for code, count in sorted(counts.items())) + '. Отрицательный HTTP-код в проверке ошибочного ввода является ожидаемым результатом; колонка «Тест» отражает итог проверки assertions.</p>'
    return intro + ''.join(blocks)


def database_section(tests):
    cases = [
        ("CRUD и повторное подключение", "test_database_crud_survives_commit_and_reconnect", "INSERT → COMMIT → новое соединение → SELECT → UPDATE → DELETE."),
        ("Откат всей транзакции", "test_failed_transaction_rolls_back_every_write", "После UPDATE выполняется INSERT с NULL в обязательном name. SQLite выдаёт IntegrityError; снимок всех лицензий после rollback совпадает со снимком до операции."),
        ("Откат операции API и аудита", "test_api_transaction_rolls_back_license_when_audit_write_fails", "Тестовый триггер намеренно прерывает запись в audit_log. API возвращает 400 с нейтральной ошибкой; добавленная лицензия также откатывается, список записей не изменяется."),
        ("Внешний ключ", "test_foreign_key_rejects_orphan_installation", "Установка с несуществующим lic отклоняется; число установок остаётся прежним."),
        ("Каскадное удаление", "test_database_cascade_removes_installations", "Удаление лицензии удаляет связанные установки через ON DELETE CASCADE."),
        ("Целостность SQLite", "test_database_integrity_check_succeeds", "PRAGMA integrity_check и PRAGMA foreign_key_check проверяют сохранённую структуру и ссылки."),
    ]
    return '<p>Все операции выполняются на временных SQLite-базах. Рабочие данные пользователя в этих проверках не используются. Запись бизнес-объекта и события аудита объединена одной транзакцией; используется WAL, ожидание занятой базы и foreign_keys=ON.</p>' + table(["Проверка", "Сценарий", "Результат из JUnit"], [[escape(title), escape(description), badge(test_status(tests, test))] for title, test, description in cases])


def metric(value, digits=2):
    return '—' if value is None else f'{value:,.{digits}f}'.replace(',', ' ')


def load_section(load, reports):
    if not isinstance(load, dict):
        return '<p class="pending-text">Полная сводка reports/load/summary.json пока отсутствует. Данные короткого smoke-прогона не подставляются вместо обязательных четырёх сценариев.</p>'
    rows = []
    for run in load.get("runs", []):
        if not run.get("data_available"):
            rows.append([str(run.get("users", "—")), '—', str(run.get("duration_seconds", "—")), *(['—'] * 9), badge("pending")])
            continue
        rows.append([str(run.get("users", "—")), str(run.get("observed_max_users", "—")), str(run.get("duration_seconds", "—")),
                     str(run.get("requests", "—")), metric(run.get("mean_response_ms")), metric(run.get("p95_response_ms")),
                     metric(run.get("requests_per_second")), metric(run.get("error_percent")),
                     metric(run.get("server_cpu_mean_percent")), metric(run.get("server_cpu_peak_percent")),
                     metric(run.get("server_rss_mean_mib")), metric(run.get("server_rss_peak_mib")), badge(run.get("status", "pending"))])
    full = load.get("mode") == "full" and {run.get("users") for run in load.get("runs", [])} == {5, 20, 50, 100}
    intro = f'<p>Тип сохранённого прогона: <b>{"четыре обязательных сценария" if full else "неполный набор сценариев"}</b>. Сервер: <code>{escape(load.get("host", "—"))}</code>, фактический процесс PID {escape(load.get("server_pid", "—"))} (исходно передан PID {escape(load.get("requested_pid", load.get("server_pid", "—")))}). Начало UTC: {escape(load.get("started_at", "—"))}; завершение UTC: {escape(load.get("finished_at", "не завершён"))}.</p>'
    intro += '<p>Процесс для измерений определяется по TCP-сокету LISTEN на целевом адресе и порту среди переданного PID и его дочерних процессов. Это исключает измерение простоя Windows-перенаправителя виртуального окружения вместо работающего сервера Flask. Первый пробный прогон с ошибочным PID исключён из итоговых измерений; в таблице используются только сохранённые измерения после исправления.</p>'
    checks = [f'{run.get("users")} пользователей: {error}' for run in load.get("runs", []) for error in run.get("measurement_errors", [])]
    if checks:
        intro += '<p class="bad-text">Проверки полноты измерений: ' + escape('; '.join(checks)) + '</p>'
    headers = ["Цель", "Достигнуто", "План, с", "Запросы", "Сред., мс", "p95, мс", "Запр./с", "Ошибки, %", "CPU сред., %", "CPU пик, %", "RAM сред., МиБ", "RAM пик, МиБ", "Итог"]
    note = '<p class="note">Locust выполняет аутентифицированные чтения API с весами 5:3:2 и паузой 0,5–1,5 с; вход выполняется один раз на виртуального пользователя, выход — при завершении. Совокупная плановая длительность — 9 минут, включая примерно 5 с разгона в каждом сценарии. Метрики включают вход, чтения и выход. Запросы не изменяют лицензии. Сервер использует временную базу и случайный пароль, удаляемые после проверки. CPU/RAM снимаются раз в секунду у процесса сервера, а не у Locust. CPU 100% означает одно логическое ядро, RAM — RSS. Это локальная среда с сервером Flask/Werkzeug для разработки; сервер и генератор конкурируют за ресурсы. Набор данных демонстрационный и невелик.</p>'
    return intro + table(headers, rows) + image_file(reports / "load" / "summary.png", "Графики фактически измеренных задержек, throughput, CPU и RAM") + '<h3>Сравнение 50 и 100 пользователей</h3><p>' + escape(load.get("comparison_50_100", "Сравнение пока отсутствует.")) + '</p>' + note


def security_section(tests, bandit):
    scenarios = [
        ("Пустой / слабый пароль", "test_registration_rejects_empty_or_weak_password", "400; учётная запись и токен не выдаются."),
        ("Неверный логин", "test_wrong_login_cannot_authenticate", "401; авторизация не происходит."),
        ("API без авторизации", "test_protected_resource_rejects_unauthorized_request", "401; данные учёта не возвращаются."),
        ("Повреждённый JSON", "test_malformed_json_returns_400", "400; только нейтральная JSON-ошибка."),
        ("Действие администратора от обычного пользователя", "test_normal_user_cannot_perform_admin_action", "403; список лицензий не изменяется."),
        ("Подмена роли при регистрации", "test_registration_cannot_assign_admin_role", "Нельзя получить роль admin через публичную регистрацию."),
        ("SQL-инъекция в логине", "test_sql_injection_login_does_not_bypass_authentication", "400/401; авторизация не обходится."),
        ("Отзыв токена после выхода", "test_logout_revokes_bearer_token", "204 при выходе, 401 при повторном использовании токена."),
        ("Истёкшая сессия", "test_expired_session_is_rejected", "401; истёкший токен не принимается."),
        ("Секреты в ответах и логах", "test_api_responses_and_logs_do_not_expose_secrets", "Пароли, bearer-токен, хеш пароля и traceback не обнаруживаются в проверенных ответах/логах."),
        ("Статические исходники и база", "test_server_does_not_serve_source_or_database_files", "404; сервер выдаёт только разрешённые файлы интерфейса."),
        ("Пароли и токены в SQLite", "test_passwords_are_salted_hashes_and_raw_tokens_are_not_stored", "Пароль проверяется через salted hash; в sessions хранится SHA-256 токена, не его исходное значение."),
    ]
    result = table(["Сценарий", "Ожидаемое поведение", "Факт из JUnit"], [[escape(name), escape(expected), badge(test_status(tests, test))] for name, test, expected in scenarios])
    if not isinstance(bandit, dict):
        return result + '<p class="pending-text">Отчёт Bandit отсутствует. Отсутствие статических замечаний не заявляется.</p>'
    findings = bandit.get("results", [])
    severity = Counter(finding.get("issue_severity", "UNKNOWN") for finding in findings)
    skipped = bandit.get("errors", [])
    totals = bandit.get("metrics", {}).get("_totals", {})
    bandit_rows = [["HIGH", str(totals.get("SEVERITY.HIGH", severity["HIGH"]))],
                   ["MEDIUM", str(totals.get("SEVERITY.MEDIUM", severity["MEDIUM"]))],
                   ["LOW", str(totals.get("SEVERITY.LOW", severity["LOW"]))],
                   ["Ошибки анализа / пропуски", str(len(skipped))]]
    result += '<h3>Статический анализ Bandit</h3><p>Данные из reports/bandit.json. CI использует порог medium/high (<code>-ll</code>); низкие замечания также видны в сводных метриках, если они присутствуют.</p>' + table(["Уровень", "Количество"], bandit_rows)
    if findings:
        result += table(["Проверка", "Файл / строка", "Уровень", "Описание"], [[escape(item.get("test_id", "")), escape(f'{Path(item.get("filename", "")).name}:{item.get("line_number", "—")}'), escape(item.get("issue_severity", "")), escape(item.get("issue_text", ""))] for item in findings])
    result += '<p>Статический анализ и перечисленные сценарии проверяют ограниченный набор свойств и не являются доказательством отсутствия всех уязвимостей. В исходном интерфейсе остаются inline-обработчики; CSP допускает <code>unsafe-inline</code>. Для публичной эксплуатации нужны отдельные проверки, HTTPS, управление учётными записями, защита входа от массовых попыток и рабочий WSGI-сервер.</p>'
    return result


def ui_section(ui, reports):
    if not isinstance(ui, dict):
        result = '<p class="pending-text">Результат браузерной проверки ещё не сохранён.</p>'
    else:
        result = '<p>Итог браузерного сценария: ' + badge(ui.get("status", "pending")) + '.</p>'
        result += '<ol>' + ''.join('<li>' + escape(item) + '</li>' for item in ui.get("checks", [])) + '</ol>'
        errors = ui.get("javascript_errors")
        if errors is not None:
            result += '<p>Зафиксировано ошибок JavaScript: <b>' + str(len(errors)) + '</b>.</p>'
            if errors:
                result += '<pre>' + escape(json.dumps(errors, ensure_ascii=False, indent=2)) + '</pre>'
    integration = read_json(reports / "integration-ui-results.json")
    if isinstance(integration, dict):
        result += '<h3>Связь проверок с рабочим проектом</h3><p>Браузерный сценарий использует обычные страницы учёта и ту же базу, что и экран контроля: ' + badge(integration.get('status', 'pending')) + '.</p>'
        result += '<ol>' + ''.join('<li>' + escape(item) + '</li>' for item in integration.get('checks', [])) + '</ol>'
        result += image_file(reports / 'integration-home.png', 'Блок контроля встроен в главную страницу системы учёта')
    desktop = reports / ('integration-quality.png' if (reports / 'integration-quality.png').exists() else 'lab8-desktop.png')
    mobile = reports / ('integration-mobile.png' if (reports / 'integration-mobile.png').exists() else 'lab8-mobile.png')
    result += image_file(desktop, "Контроль текущих данных проекта и реальные API-проверки в браузере")
    result += image_file(mobile, "Контроль проекта в браузере, ширина 390 px", "max-width:430px")
    return result


def architecture():
    diagram = '''<div class="architecture" role="img" aria-label="Браузер общается по HTTP JSON с Flask API; аутентификация и валидация проверяют запросы; сервер выполняет SQL-транзакции в SQLite"><div class="node"><b>Браузер / АРМ кафедры</b><span>HTML · CSS · JavaScript<br>server.js · lab8.js</span></div><div class="arrow">HTTP JSON + Bearer ↓<br>HTTP status + JSON ↑</div><div class="node"><b>Flask REST API</b><span>Маршруты CRUD · права admin/user<br>валидация · нейтральные ошибки</span></div><div class="arrow">Параметризованный SQL ↓<br>COMMIT / ROLLBACK ↑</div><div class="node"><b>SQLite / WAL</b><span>users · sessions · licenses<br>installations · settings · audit_log</span></div></div>'''
    components = [
        ("Интерфейс", "Вход, лицензии, установки, бюджет, языки, экспорт, страница №8", "Сервер недоступен; некорректный ввод или разметка данных", "Браузерный сценарий → HTTP API → SQLite; адаптивная страница"),
        ("Сервер", "Flask; обработка запросов, бизнес-операции и аудит", "База занята; ошибка записи объекта или события аудита", "CRUD по реальному HTTP; контролируемая ошибка и rollback"),
        ("База данных", "SQLite; внешние ключи, ограничения, WAL и транзакции", "NULL/пустое обязательное поле; установка с отсутствующей лицензией", "Повторное подключение, FK, cascade, integrity_check"),
        ("Аутентификация / роли", "Пароли Werkzeug scrypt; случайные bearer-токены, срок сессии, admin/user", "Неверный пароль; поддельный или истёкший токен", "Вход, выход, истечение сессии, запрет действий администратора"),
        ("REST API", "JSON-контракты GET / POST / PUT / DELETE", "Повреждённый/пустой JSON; отсутствующий идентификатор", "Статусы 200/201/204/400/401/403/404 и тела ответов"),
        ("Безопасность", "Валидация, параметризованный SQL, allowlist файлов, заголовки, экранирование и аудит", "Попытка SQL-инъекции; утечка токена/пароля в ошибку или лог", "Негативные сценарии по HTTP, проверка логов, Bandit"),
    ]
    return '<p>Серверный режим соединяет существующий интерфейс с общей базой учёта. Администратор изменяет данные; зарегистрированный пользователь просматривает их. Offline-демонстрация через <code>file://</code> остаётся отдельным учебным режимом с localStorage и не используется как защищённый сервер.</p>' + diagram + table(["Компонент", "Назначение", "Не менее двух вероятных отказов", "Интеграционные проверки"], [[escape(cell) for cell in row] for row in components])


def tools_section():
    packages = ["Flask", "Werkzeug", "pytest", "requests", "locust", "psutil", "bandit", "matplotlib", "playwright"]
    rows = [["Python", escape(platform.python_version())]]
    for package in packages:
        try:
            version = metadata.version(package)
        except metadata.PackageNotFoundError:
            version = "не установлен в среде сборки отчёта"
        rows.append([escape(package), escape(version)])
    try:
        import sqlite3
        rows.append(["SQLite", escape(sqlite3.sqlite_version)])
    except ImportError:
        pass
    return '<p>Версии получены в среде сборки отчёта через metadata установленных пакетов; они не выданы за сведения о GitHub runner.</p>' + table(["Инструмент", "Фактическая версия"], rows)


def corrections():
    rows = [
        ("Данные только в localStorage", "Добавлен сервер Flask и SQLite; интерфейс читает и изменяет серверные записи по API."),
        ("Демо admin/1234 и простой браузерный hash", "При первом запуске сервера задаётся собственный пароль длиной 10–128 символов с верхним/нижним регистром и цифрой; пароль хранится как salted scrypt hash Werkzeug. Демо-пароль сохраняется только в offline-режиме."),
        ("Права проверялись только на клиенте", "Добавлена проверка bearer-сессии и роли на каждом защищённом серверном маршруте; публичная регистрация выдаёт роль user."),
        ("Ошибочные JSON, числа и ссылки без единой серверной проверки", "Валидация тела JSON, конечных чисел, целых количеств, дат и обязательных полей; внешние ключи SQLite и нейтральные ошибки API."),
        ("Нет атомарной записи объекта и аудита", "Операция и событие аудита записываются одной транзакцией; намеренный сбой аудита проверяется отдельным тестом rollback."),
        ("Не было повторяемого контроля качества", "Добавлены pytest, реальные HTTP-тесты, сценарии Locust, Bandit и workflow GitHub Actions с артефактами."),
        ("Копирование таблицы могло передать формулу в Excel", "Копирование и CSV используют защиту значений с формульными префиксами и экранирование кавычек."),
        ("Во время проверки: Windows venv запускает Flask дочерним процессом", "Первый нагрузочный прогон снимал CPU/RAM с простаивающего перенаправителя python.exe и исключён из итоговых данных. Скрипт теперь находит реальный TCP-listener по адресу и порту, записывает исходный и фактический PID; сценарии запущены заново. Очистка завершает всё принадлежащее тесту дерево процессов."),
    ]
    return table(["Обнаруженное ограничение исходного проекта", "Внесённое изменение"], [[escape(cell) for cell in row] for row in rows])


def ci_section():
    workflow = ROOT / '.github' / 'workflows' / 'test.yml'
    exists = workflow.exists()
    text = '<p>Файл <code>.github/workflows/test.yml</code> ' + ('создан' if exists else 'пока отсутствует') + '. Конфигурация запускается на push, pull_request и workflow_dispatch; устанавливает зависимости, проверяет синтаксис JavaScript, выполняет pytest с JUnit/HTML/coverage, запускает Bandit и сохраняет артефакты.</p>'
    text += '<p class="note"><b>Реального прогона GitHub Actions в этом отчёте нет.</b> Рабочая папка изначально не была Git-репозиторием; удалённый репозиторий и учётная запись для публикации не были предоставлены. Локальные результаты ниже не обозначаются как результат GitHub. Скриншот CI отсутствует; его нужно добавить после фактического запуска.</p>'
    text += '<ol><li>Создать репозиторий GitHub и загрузить код вместе с workflow; не загружать рабочую SQLite-базу, окружение и пароли.</li><li>Открыть вкладку Actions и дождаться прогона «Lab 8 quality checks».</li><li>Сохранить реальную ссылку на запуск, итог и скриншот; скачать lab8-quality-results.</li><li>Для учебной проверки отказа внести контролируемое изменение в отдельной ветке, увидеть падение соответствующего теста, исправить и повторить запуск.</li></ol>'
    if exists:
        text += '<details><summary>Фактическая конфигурация workflow</summary><pre>' + escape(workflow.read_text(encoding='utf-8')) + '</pre></details>'
    return text


def questions():
    items = [
        ("Какова цель интеграционного тестирования?", "Проверить совместную работу компонентов и передачу данных между ними, например API и SQLite."),
        ("Чем Unit Testing отличается от Integration Testing?", "Unit-тест изолирует небольшой участок логики; интеграционный тест проверяет связку компонентов с реальными контрактами и зависимостями."),
        ("Что означают HTTP-статусы при тестировании REST?", "200 — успешное чтение/изменение, 201 — создание, 204 — удаление без тела, 400 — ошибочные данные, 401 — нет действующей авторизации, 403 — нет права, 404 — ресурс отсутствует."),
        ("Какие бывают нагрузочные проверки?", "Нагрузка в ожидаемом диапазоне, стресс выше расчётного предела, длительная проверка стабильности и резкие всплески. Здесь выполнены сценарии растущего числа пользователей."),
        ("Что описывают Response Time и Throughput?", "Время ответа — задержку отдельного запроса; throughput — число обработанных запросов в секунду. p95 показывает границу, в которую укладываются 95% измеренных запросов."),
        ("Как обеспечивается целостность SQL-транзакций?", "Операции объединяются в BEGIN/COMMIT, при ошибке выполняется ROLLBACK; ограничения NOT NULL/CHECK и внешние ключи отклоняют несогласованные записи."),
        ("Каковы задачи тестирования безопасности?", "Проверить ввод, аутентификацию, права доступа, хранение секретов, ошибки и журналы на выбранных негативных сценариях."),
        ("Для чего используется pytest?", "Для повторяемого запуска assertions с фикстурами, параметризацией, изоляцией тестовых данных и сохранением результатов."),
        ("Как CI/CD влияет на качество проекта?", "Автоматический запуск проверок при изменении кода быстро выявляет регрессии; JUnit, coverage и статический анализ сохраняются как артефакты проверки."),
        ("Каковы ограничения автоматизированных тестов?", "Они покрывают только заданные случаи и окружение, требуют актуальных ожиданий и не заменяют оценку удобства, нагрузку на реальных данных и независимый аудит."),
        ("Что менять, если система не выдерживает нагрузку?", "Сначала измерить причину: запросы SQLite, блокировки записи, хеширование при входе, число обработчиков. Затем подобрать индексы, рабочий WSGI-сервер, кэширование подходящих чтений или другую БД по подтверждённому ограничению."),
        ("Почему нужно документировать результаты?", "Фактические параметры, статусы, исходные файлы и условия прогона позволяют воспроизвести проверку и отличить исправление дефекта от предположения."),
    ]
    return ''.join(f'<details><summary>{index}. {escape(question)}</summary><p>{escape(answer)}</p></details>' for index, (question, answer) in enumerate(items, 1))


def conclusion(tests, load, ui):
    counts = Counter(case["status"] for case in tests)
    parts = []
    if tests:
        parts.append(f'В сохранённом JUnit: {len(tests)} тестовых случаев, пройдено {counts["passed"]}, ошибок {counts["failed"] + counts["error"]}, пропущено {counts["skipped"]}.')
    else:
        parts.append('Результаты pytest пока не сохранены; успешный прогон не заявляется.')
    runs = load.get('runs', []) if isinstance(load, dict) else []
    full_ok = load and load.get('mode') == 'full' and {run.get('users') for run in runs} == {5, 20, 50, 100} and all(run.get('status') == 'completed' and run.get('data_available') for run in runs)
    parts.append('Сохранены результаты всех четырёх обязательных нагрузочных сценариев.' if full_ok else 'Полный успешный набор нагрузочных сценариев пока не подтверждён сохранённой сводкой.')
    if isinstance(ui, dict):
        parts.append(f'Браузерный сценарий: {"пройден" if ui.get("status") == "passed" else "не подтверждён"}.')
    parts.append('CI настроен в коде; запуск на GitHub и его скриншот остаются невыполненными без удалённого репозитория. Локальные измерения относятся к учебной среде и демонстрационной базе.')
    return '<p>' + escape(' '.join(parts)) + '</p>'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reports', type=Path, default=ROOT / 'reports')
    parser.add_argument('--output', type=Path, default=ROOT / 'lab8-report.html')
    args = parser.parse_args()
    tests = parse_junit(args.reports / 'junit.xml')
    evidence = read_json(args.reports / 'api-results.json')
    bandit = read_json(args.reports / 'bandit.json')
    load = read_json(args.reports / 'load' / 'summary.json')
    ui = read_json(args.reports / 'ui-results.json')
    generated = local_now().strftime('%d.%m.%Y %H:%M:%S %z')
    sections = [
        ('aim', '1. Цель работы', '<p>Дополнить систему учёта лицензий ПО кафедры реальным сервером и базой данных, проверить взаимодействие компонентов, устойчивость под нагрузкой и ограничения доступа; автоматизировать повторяемый контроль качества и сохранить проверяемые результаты.</p>'),
        ('architecture', '2. Архитектура и возможные отказы', architecture()),
        ('tools', '3. Использованные инструменты', tools_section()),
        ('tests', '4. Автоматизированные проверки', pytest_section(tests, args.reports)),
        ('api', '5. Интеграционное тестирование REST API', api_section(evidence)),
        ('database', '6. Данные и транзакции SQLite', database_section(tests)),
        ('load', '7. Нагрузочное тестирование', load_section(load, args.reports)),
        ('security', '8. Проверки безопасности и Bandit', security_section(tests, bandit)),
        ('ui', '9. Проверка интерфейса в браузере', ui_section(ui, args.reports)),
        ('fixes', '10. Выявленные ограничения и исправления', corrections()),
        ('ci', '11. CI/CD: конфигурация и фактический статус', ci_section()),
        ('questions', '12. Ответы на контрольные вопросы', questions()),
        ('conclusion', '13. Заключение', conclusion(tests, load, ui)),
    ]
    navigation = ''.join(f'<a href="#{anchor}">{escape(title)}</a>' for anchor, title, _ in sections)
    content = ''.join(f'<section id="{anchor}"><h2>{escape(title)}</h2>{body}</section>' for anchor, title, body in sections)
    document = f'''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Лабораторная работа №8 — АРМ кафедры</title>
<style>:root{{font-family:"Segoe UI",system-ui,sans-serif;color:#183332;background:#edf3f2;font-size:15px}}*{{box-sizing:border-box}}body{{margin:0;line-height:1.6}}main{{max-width:1180px;margin:30px auto;padding:42px;background:#fff;border-radius:18px;box-shadow:0 8px 40px #16352e0a}}h1,h2,h3{{line-height:1.25}}h1{{font-size:34px;max-width:900px}}h2{{font-size:24px;padding-bottom:12px;border-bottom:2px solid #dcebe7;margin:0 0 20px}}h3{{font-size:18px}}section{{margin-top:46px;scroll-margin-top:20px}}.eyebrow{{font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:#0b8473;font-weight:800}}.cover{{padding:12px 0 30px}}.fields{{max-width:680px;margin:28px 0}}.fields p{{display:flex;gap:12px;align-items:end}}.blank{{flex:1;min-width:100px;border-bottom:1px dotted #668b83;height:24px}}.note{{background:#f0f7f4;border-left:4px solid #148775;padding:14px 18px;border-radius:5px}}nav{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px 20px;padding:20px;background:#f4f8f7;border-radius:10px}}a{{color:#087a69;text-underline-offset:3px}}nav a{{font-size:14px}}.scroll{{overflow:auto;max-width:100%;margin:18px 0}}table{{border-collapse:collapse;width:100%;font-size:13px}}th,td{{text-align:left;vertical-align:top;border:1px solid #d8e5e1;padding:10px 12px}}th{{background:#eaf4f0;color:#25534a;font-weight:700}}tr:nth-child(even) td{{background:#fbfdfc}}pre{{margin:0;white-space:pre-wrap;overflow-wrap:anywhere;font:12px/1.5 Consolas,monospace;max-height:500px;overflow:auto}}code{{font:12px Consolas,monospace;overflow-wrap:anywhere}}details{{border:1px solid #dce8e3;border-radius:8px;padding:12px 15px;margin:9px 0}}summary{{cursor:pointer;font-weight:600}}details[open] summary{{margin-bottom:12px}}.tag{{white-space:nowrap;display:inline-block;padding:2px 8px;border-radius:20px;font-size:11px;font-weight:700}}.ok{{background:#daf2e6;color:#137346}}.bad{{background:#ffe5e2;color:#a6372b}}.pending{{background:#fff0d4;color:#8e651d}}.pending-text{{color:#82652c}}.bad-text{{color:#a6372b}}figure{{margin:22px 0}}figure img{{width:100%;height:auto;border:1px solid #d8e5e1;border-radius:8px}}figcaption{{font-size:12px;color:#5c7770;margin-top:6px}}.architecture{{max-width:620px;margin:25px auto;text-align:center}}.node{{border:1px solid #b8d7cd;border-radius:12px;padding:18px;background:#f1f8f5}}.node b{{display:block;font-size:17px}}.node span{{display:block;color:#55766b;font-size:13px;margin-top:8px}}.arrow{{padding:10px;color:#287968;font-size:12px;font-weight:700}}footer{{margin-top:40px;padding-top:20px;border-top:1px solid #dce8e3;color:#5c7770;font-size:12px}}@media(max-width:700px){{main{{margin:0;padding:22px;border-radius:0}}h1{{font-size:27px}}nav{{grid-template-columns:1fr}}th,td{{padding:8px}}}}@media print{{:root{{background:#fff}}main{{margin:0;max-width:none;padding:0;box-shadow:none}}nav{{display:none}}section{{break-before:auto}}h2,h3{{break-after:avoid}}figure,.node{{break-inside:avoid}}details{{border:0;padding:0}}details>*{{display:block!important}}pre{{max-height:none}}.cover{{break-after:page}}}}</style></head>
<body><main><header class="cover"><p class="eyebrow">Пәні: Ақпараттық жүйелердің қолданбалы бағдарламалық жасақтамасы</p><div class="fields"><p>Учебное заведение <span class="blank"></span></p><p>Кафедра <span class="blank"></span></p></div><h1>Лабораторная работа №8</h1><p>Комплексное интеграционное, нагрузочное и безопасностное тестирование информационной системы. Автоматизация контроля качества программного проекта.</p><p><b>Проект:</b> АРМ кафедры — учёт лицензий программного обеспечения.</p><div class="fields"><p>Выполнил(а) <span class="blank"></span></p><p>Группа <span class="blank"></span></p><p>Проверил(а) <span class="blank"></span></p></div><p><b>Дата:</b> {CLIENT_DATE} · Asia/Oral</p><p class="note">Отчёт собран из локально сохранённых результатов проверок. Отсутствующие данные обозначаются явно. Скриншоты и графики встроены в этот HTML и доступны без отдельных файлов.</p></header><nav aria-label="Содержание">{navigation}</nav>{content}<footer>Учебная дата: {CLIENT_DATE}. Сборка: {escape(generated)} (Asia/Oral). Первичные данные: reports/junit.xml, reports/api-results.json, reports/bandit.json, reports/load/summary.json, reports/ui-results.json. Отчёт создаётся командой <code>python scripts/build_lab_report.py</code>.</footer></main></body></html>'''
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(document, encoding='utf-8')
    emit_ui_results(tests, bandit, load, coverage_percent(args.reports / 'coverage.xml'), ROOT / 'lab8-results.js')
    print(f'Lab 8 report: {args.output.resolve()}')
    print(f'JUnit cases: {len(tests)}; API evidence: {len(evidence) if isinstance(evidence, list) else 0}; full load summary: {bool(load)}; browser evidence: {bool(ui)}')


if __name__ == '__main__':
    main()
