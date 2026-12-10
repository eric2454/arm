"""Run the four laboratory scenarios and sample the specified server process."""

from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit

import psutil

ROOT = Path(__file__).resolve().parents[1]
FULL_SCENARIOS = ((5, 60), (20, 120), (50, 180), (100, 180))


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def resolve_server_process(requested_pid, host_url):
    """Find the actual listener beneath Windows venv launcher/redirector processes."""
    address = urlsplit(host_url)
    port = address.port or (443 if address.scheme == 'https' else 80)
    allowed_addresses = {address.hostname, '0.0.0.0', '::'}
    if address.hostname == 'localhost':
        allowed_addresses.update({'127.0.0.1', '::1'})
    parent = psutil.Process(requested_pid)
    candidates = [parent, *parent.children(recursive=True)]
    listeners = []
    for process in candidates:
        try:
            connections = process.net_connections(kind='tcp')
        except (psutil.AccessDenied, psutil.NoSuchProcess):
            continue
        if any(connection.status == psutil.CONN_LISTEN
               and connection.laddr.port == port
               and connection.laddr.ip in allowed_addresses for connection in connections):
            if process.pid == requested_pid:
                return process
            listeners.append(process)
    if len(listeners) == 1:
        return listeners[0]
    if not listeners:
        raise RuntimeError(f'PID {requested_pid} and its descendants do not listen on the target local port {port}')
    raise RuntimeError('Multiple descendant processes listen on the target port; supply the actual server PID')


def validate_measurements(prefix, expected_users):
    """Fail closed when an apparently successful Locust run generated no useful load."""
    stats_path = Path(str(prefix) + "_stats.csv")
    history_path = Path(str(prefix) + "_stats_history.csv")
    errors = []
    if not stats_path.exists() or not history_path.exists():
        return {"measurement_errors": ["Locust statistics or history CSV is missing"]}
    with stats_path.open(encoding="utf-8-sig", newline="") as source:
        stats = list(csv.DictReader(source))
    with history_path.open(encoding="utf-8-sig", newline="") as source:
        history = list(csv.DictReader(source))
    aggregate = next((row for row in stats if row.get("Name") == "Aggregated"), {})
    requests = int(float(aggregate.get("Request Count") or 0))
    observed_users = max((int(float(row.get("User Count") or 0)) for row in history), default=0)
    login = next((row for row in stats if row.get("Name") == "POST /api/auth/login"), {})
    successful_logins = int(float(login.get("Request Count") or 0)) - int(float(login.get("Failure Count") or 0))
    if requests == 0:
        errors.append("No HTTP requests were measured")
    if observed_users < expected_users:
        errors.append(f"Target concurrency not reached: observed {observed_users}, expected {expected_users}")
    if successful_logins < expected_users:
        errors.append(f"Too few authenticated users: {successful_logins}, expected {expected_users}")
    for endpoint in ("GET /api/state", "GET /api/licenses", "GET /api/installations"):
        row = next((row for row in stats if row.get("Name") == endpoint), {})
        successes = int(float(row.get("Request Count") or 0)) - int(float(row.get("Failure Count") or 0))
        if successes <= 0:
            errors.append(f"No successful API reads for {endpoint}")
    return {"measurement_errors": errors, "observed_max_users": observed_users,
            "successful_logins": successful_logins, "request_count": requests}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="http://127.0.0.1:5001")
    parser.add_argument("--server-pid", required=True, type=int)
    parser.add_argument("--output", type=Path, default=ROOT / "reports" / "load")
    parser.add_argument("--quick", action="store_true", help="Separate 5-user/10-second smoke run")
    args = parser.parse_args()
    host = urlsplit(args.host)
    if host.scheme not in {"http", "https"} or host.hostname not in {"localhost", "127.0.0.1", "::1"}:
        parser.error("Use the local test server: localhost, 127.0.0.1 or ::1")
    if host.username or host.password or host.query or host.fragment or host.path not in {"", "/"}:
        parser.error("--host must contain only scheme, local host and port")
    if not os.environ.get("LOAD_PASSWORD"):
        parser.error("Set LOAD_PASSWORD in the environment (never in the command line)")
    try:
        server = resolve_server_process(args.server_pid, args.host)
        process_name = server.name()
        server.cpu_percent(interval=None)
    except (psutil.Error, RuntimeError, ValueError) as error:
        parser.error(f"Cannot monitor server process: {error}")
    if server.pid != args.server_pid:
        print(f'Resolved server launcher PID {args.server_pid} to listener PID {server.pid}', flush=True)

    args.output.mkdir(parents=True, exist_ok=True)
    scenarios = ((5, 10),) if args.quick else FULL_SCENARIOS
    manifest_path = args.output / ("quick-runs.json" if args.quick else "runs.json")
    manifest = {
        "mode": "quick" if args.quick else "full",
        "started_at": utc_now(),
        "host": args.host.rstrip("/"),
        "requested_pid": args.server_pid,
        "server_pid": server.pid,
        "process_resolution": 'direct listener' if server.pid == args.server_pid else 'descendant listener (launcher resolved)',
        "server_process": process_name,
        "platform": platform.platform(),
        "logical_cpus": psutil.cpu_count(),
        "python": platform.python_version(),
        "cpu_definition": "Server process CPU; 100% equals one fully used logical core",
        "memory_definition": "Server process resident set size (RSS), MiB",
        "wait_time_seconds": [0.5, 1.5],
        "runs": [],
    }

    def save_manifest():
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    save_manifest()
    failed = False
    for users, duration in scenarios:
        label = f"{'quick-' if args.quick else ''}users-{users}"
        prefix = args.output / label
        samples_path = args.output / f"{label}-resources.csv"
        log_path = args.output / f"{label}.log"
        command = [
            sys.executable, "-m", "locust",
            "-f", str(ROOT / "load_tests" / "locustfile.py"),
            "--headless", "--host", args.host.rstrip("/"),
            "--users", str(users), "--spawn-rate", str(max(1, users // 5)),
            "--run-time", f"{duration}s", "--stop-timeout", "10",
            "--csv", str(prefix), "--csv-full-history",
            "--html", str(prefix) + ".html",
            "--only-summary",
        ]
        run = {"users": users, "duration_seconds": duration, "label": label,
               "started_at": utc_now(), "status": "running"}
        manifest["runs"].append(run)
        save_manifest()
        print(f"Starting {label}: {users} users, {duration} seconds", flush=True)
        started = time.monotonic()
        monitor_error = None
        with log_path.open("w", encoding="utf-8") as log, samples_path.open("w", newline="", encoding="utf-8") as samples:
            writer = csv.DictWriter(samples, fieldnames=["elapsed_seconds", "timestamp_utc", "server_cpu_percent", "server_rss_mib"])
            writer.writeheader()
            server.cpu_percent(interval=None)
            child = subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)  # nosec B603: fixed argv, no shell
            try:
                while child.poll() is None:
                    # Prime once above and sample after waiting; do not record psutil's meaningless first 0%.
                    time.sleep(1)
                    try:
                        with server.oneshot():
                            writer.writerow({
                                "elapsed_seconds": round(time.monotonic() - started, 3),
                                "timestamp_utc": utc_now(),
                                "server_cpu_percent": server.cpu_percent(interval=None),
                                "server_rss_mib": round(server.memory_info().rss / 1024**2, 3),
                            })
                        samples.flush()
                    except psutil.Error as error:
                        monitor_error = str(error)
                        child.terminate()
                        break
                return_code = child.wait(timeout=40)
            except (KeyboardInterrupt, subprocess.TimeoutExpired):
                child.terminate()
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
                run.update(status="interrupted", finished_at=utc_now())
                save_manifest()
                raise
        run.update(
            status="completed" if return_code == 0 and monitor_error is None else "failed",
            finished_at=utc_now(),
            wall_seconds=round(time.monotonic() - started, 3),
            exit_code=return_code,
            stats_csv=f"{label}_stats.csv",
            resources_csv=samples_path.name,
            html_report=f"{label}.html",
            log=log_path.name,
        )
        run.update(validate_measurements(prefix, users))
        if run["measurement_errors"]:
            run["status"] = "failed"
        if monitor_error:
            run["monitor_error"] = monitor_error
        failed = failed or run["status"] != "completed"
        save_manifest()
        print(f"Finished {label}: {run['status']} (exit {return_code})", flush=True)
        for error in run["measurement_errors"]:
            print(f"  Measurement check: {error}", flush=True)
        if monitor_error:
            break
    manifest["finished_at"] = utc_now()
    save_manifest()
    report_command = [sys.executable, str(ROOT / "scripts" / "build_load_report.py"), "--manifest", str(manifest_path)]
    result = subprocess.run(report_command, cwd=ROOT, check=False)  # nosec B603: fixed argv, no shell
    return 1 if failed or result.returncode else 0


if __name__ == "__main__":
    raise SystemExit(main())
