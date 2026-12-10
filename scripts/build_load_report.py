"""Build portable load-test tables and plots from actual Locust/psutil output."""

from __future__ import annotations

import argparse
import base64
import csv
import html
import io
import json
from pathlib import Path
import statistics


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def number(value):
    return float(value or 0)


def summarize(run, folder):
    if "stats_csv" not in run or not (folder / run["stats_csv"]).exists():
        return {**run, "data_available": False}
    rows = read_csv(folder / run["stats_csv"])
    aggregate = next((row for row in rows if row.get("Name") == "Aggregated"), None)
    if aggregate is None:
        return {**run, "data_available": False}
    samples = read_csv(folder / run["resources_csv"])
    cpu = [number(row["server_cpu_percent"]) for row in samples]
    rss = [number(row["server_rss_mib"]) for row in samples]
    requests = int(number(aggregate.get("Request Count")))
    failures = int(number(aggregate.get("Failure Count")))
    return {
        **run, "data_available": True,
        "requests": requests, "failures": failures,
        "error_percent": 100 * failures / requests if requests else None,
        "mean_response_ms": number(aggregate.get("Average Response Time")),
        "median_response_ms": number(aggregate.get("Median Response Time")),
        "p95_response_ms": number(aggregate.get("95%")),
        "max_response_ms": number(aggregate.get("Max Response Time")),
        "requests_per_second": number(aggregate.get("Requests/s")),
        "server_cpu_mean_percent": statistics.mean(cpu) if cpu else None,
        "server_cpu_peak_percent": max(cpu) if cpu else None,
        "server_rss_mean_mib": statistics.mean(rss) if rss else None,
        "server_rss_peak_mib": max(rss) if rss else None,
        "resource_samples": len(samples),
        "endpoints": [row for row in rows if row.get("Name") != "Aggregated"],
    }


def fmt(value, digits=2):
    return "—" if value is None else f"{value:,.{digits}f}".replace(",", " ")


def comparison(runs):
    selected = {row["users"]: row for row in runs if row.get("data_available")}
    if 50 not in selected or 100 not in selected:
        return "Сравнение 50 и 100 пользователей доступно после полного запуска обоих сценариев."
    a, b = selected[50], selected[100]
    change = b["mean_response_ms"] - a["mean_response_ms"]
    direction = "выросло" if change > 0 else "снизилось" if change < 0 else "не изменилось"
    text = (
        f"При переходе от 50 к 100 пользователям среднее время ответа {direction}: "
        f"{fmt(a['mean_response_ms'])} → {fmt(b['mean_response_ms'])} мс; "
        f"p95: {fmt(a['p95_response_ms'])} → {fmt(b['p95_response_ms'])} мс. "
        f"Пропускная способность: {fmt(a['requests_per_second'])} → {fmt(b['requests_per_second'])} запросов/с. "
        f"Доля ошибок: {fmt(a['error_percent'])}% → {fmt(b['error_percent'])}%. "
        f"Средняя загрузка CPU сервера: {fmt(a['server_cpu_mean_percent'])}% → {fmt(b['server_cpu_mean_percent'])}%; "
        f"пиковая RAM: {fmt(a['server_rss_peak_mib'])} → {fmt(b['server_rss_peak_mib'])} МиБ. "
    )
    if b["error_percent"]:
        text += "В сценарии 100 пользователей есть ошибки: причины нужно проверить в CSV failures и журнале запуска. "
    else:
        text += "В измеренном сценарии 100 пользователей ошибок запросов не зафиксировано. "
    text += (
        "CPU и RAM имеют разные единицы измерения, поэтому их нельзя напрямую сравнить как «более нагруженный» ресурс. "
        "Для поиска ограничения сначала следует отдельно измерить вход с хешированием паролей, чтение SQLite и ожидание запросов; "
        "при подтверждённом ограничении применить рабочий WSGI-сервер, индексы и профилирование запросов."
    )
    return text


def render_plot(runs, folder, prefix):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    data = [row for row in runs if row.get("data_available")]
    if not data:
        return ""
    users = [row["users"] for row in data]
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), constrained_layout=True)
    axes[0, 0].plot(users, [row["mean_response_ms"] for row in data], "o-", label="Mean")
    axes[0, 0].plot(users, [row["p95_response_ms"] for row in data], "s-", label="p95")
    axes[0, 0].set_ylabel("Response time, ms")
    axes[0, 0].legend()
    axes[0, 1].plot(users, [row["requests_per_second"] for row in data], "o-", color="#148c79")
    axes[0, 1].set_ylabel("Requests / second")
    axes[1, 0].plot(users, [row["server_cpu_mean_percent"] for row in data], "o-", label="Mean")
    axes[1, 0].plot(users, [row["server_cpu_peak_percent"] for row in data], "s--", label="Peak")
    axes[1, 0].set_ylabel("Server CPU, % of one logical core")
    axes[1, 0].legend()
    axes[1, 1].plot(users, [row["server_rss_peak_mib"] for row in data], "o-", color="#9361b8")
    axes[1, 1].set_ylabel("Server peak RSS, MiB")
    for axis in axes.flat:
        axis.set_xlabel("Virtual users")
        axis.set_xticks(users)
        axis.grid(alpha=0.2)
    fig.suptitle("License inventory API — measured load test")
    fig.savefig(folder / f"{prefix}.png", dpi=160)
    fig.savefig(folder / f"{prefix}.svg")
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=140)
    plt.close(fig)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("reports/load/runs.json"))
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    folder = args.manifest.parent
    runs = [summarize(run, folder) for run in manifest["runs"]]
    summary = {key: value for key, value in manifest.items() if key != "runs"}
    summary.update(runs=runs, comparison_50_100=comparison(runs))
    prefix = "quick-summary" if manifest["mode"] == "quick" else "summary"
    (folder / f"{prefix}.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    plot = render_plot(runs, folder, prefix)
    rows = []
    details = []
    for run in runs:
        if not run.get("data_available"):
            rows.append(f"<tr><td>{run['users']}</td><td colspan='12'>Нет данных: {html.escape(run['status'])}</td></tr>")
            continue
        cells = [str(run["users"]), str(run.get("observed_max_users", "—")), str(run["duration_seconds"]), str(run["requests"]),
                 str(run["failures"]), fmt(run["mean_response_ms"]), fmt(run["p95_response_ms"]),
                 fmt(run["requests_per_second"]), fmt(run["error_percent"]),
                 fmt(run["server_cpu_mean_percent"]), fmt(run["server_cpu_peak_percent"]),
                 fmt(run["server_rss_peak_mib"]), html.escape(run["status"])]
        rows.append("<tr>" + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>")
        details.append(
            f"<li>{run['users']} пользователей: "
            f"<a href='{html.escape(run['html_report'])}'>Locust HTML</a> · "
            f"<a href='{html.escape(run['stats_csv'])}'>CSV запросов</a> · "
            f"<a href='{html.escape(run['resources_csv'])}'>CPU/RAM CSV</a> · "
            f"<a href='{html.escape(run['log'])}'>журнал</a></li>"
        )
        for error in run.get("measurement_errors", []):
            details.append(f"<li>{run['users']} пользователей, проверка измерений: {html.escape(error)}</li>")
    mode_label = "ПОЛНЫЙ ПРОГОН" if manifest["mode"] == "full" else "КОРОТКАЯ ПРОВЕРКА — не полный прогон лабораторной"
    image_html = f"<img alt='Графики фактических метрик нагрузки' src='data:image/png;base64,{plot}'>" if plot else ""
    document = f"""<!doctype html>
<html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Лабораторная №8 — нагрузочное тестирование</title>
<style>body{{font:15px/1.55 system-ui,sans-serif;color:#18312f;background:#edf4f3;margin:0}}main{{max-width:1200px;margin:32px auto;padding:28px;background:white;border-radius:16px}}h1{{line-height:1.2}}.badge{{font-weight:700;color:#087765}}.scroll{{overflow:auto}}table{{border-collapse:collapse;width:100%;font-size:13px}}td,th{{border:1px solid #d4e1df;padding:9px;text-align:right}}th{{background:#e8f3f0}}th:first-child,td:first-child{{text-align:left}}img{{width:100%;height:auto}}a{{color:#087765}}.note{{background:#f3f6f5;padding:16px;border-radius:8px}}code{{overflow-wrap:anywhere}}@media print{{body{{background:white}}main{{margin:0;padding:0}}}}</style>
<main><p class="badge">{mode_label}</p><h1>Нагрузочное тестирование АРМ кафедры</h1>
<p>Источник: реальные запросы Locust к <code>{html.escape(manifest['host'])}</code> и измерения psutil процесса сервера PID {manifest['server_pid']} ({html.escape(manifest['server_process'])}).</p>
<p>Начало (UTC): {html.escape(manifest['started_at'])}. Окончание (UTC): {html.escape(manifest.get('finished_at', 'прогон не завершён'))}. Среда: {html.escape(manifest['platform'])}; Python {html.escape(manifest['python'])}; логических CPU: {manifest['logical_cpus']}.</p>
<h2>Фактические результаты</h2><div class="scroll"><table><thead><tr><th>Цель, польз.</th><th>Достигнуто</th><th>План, с</th><th>Запросы</th><th>Ошибки</th><th>Среднее, мс</th><th>p95, мс</th><th>Запр./с</th><th>Ошибки, %</th><th>CPU сред., %</th><th>CPU пик, %</th><th>RAM пик, МиБ</th><th>Запуск</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
{image_html}<h2>Сравнение 50 и 100 пользователей</h2><p>{html.escape(summary['comparison_50_100'])}</p>
<h2>Методика и границы измерений</h2><div class="note"><p>Каждый виртуальный пользователь входит один раз, затем читает состояние системы, лицензии и установки с весами 5:3:2 и паузой 0,5–1,5 с. При завершении пользователь выходит. Метрики Locust включают вход, чтения и выход; отдельные маршруты представлены в исходных CSV и HTML.</p><p>Плановая длительность включает разгон до целевого количества пользователей (около 5 с). Ожидание завершения текущих запросов может увеличить фактическое время процесса. Средняя задержка и p95 получены из агрегата Locust; throughput — фактический Requests/s Locust. Доля ошибок — число неуспешных запросов / все запросы × 100.</p><p>CPU и RAM измеряются у процесса сервера раз в секунду, включая запуск нагрузки и завершение. CPU 100% означает одно полностью занятое логическое ядро; значение может превышать 100%. RAM — резидентная память RSS, не весь объём памяти компьютера. Генератор нагрузки работает на том же компьютере и конкурирует за ресурсы. Набор демонстрационных данных мал; результат описывает этот локальный прогон и не определяет производственную ёмкость сервера.</p></div>
<h2>Исходные файлы</h2><ul>{''.join(details)}</ul><p><a href="{prefix}.json">Машиночитаемая сводка JSON</a> · <a href="{prefix}.png">PNG графика</a> · <a href="{prefix}.svg">SVG графика</a></p>
<p>Методика: <a href="https://docs.locust.io/en/stable/running-without-web-ui.html">официальная документация Locust</a>; <a href="https://psutil.readthedocs.io/">документация psutil</a>.</p></main></html>"""
    destination = folder / f"{prefix}.html"
    destination.write_text(document, encoding="utf-8")
    print(f"Load report: {destination.resolve()}")


if __name__ == "__main__":
    main()
