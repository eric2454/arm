"""Run all Lab 8 load scenarios against a disposable local database."""

from pathlib import Path
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time

import requests
import psutil

ROOT = Path(__file__).resolve().parents[1]


def stop_server_tree(server):
    """Stop both the Windows venv redirector and the process running Flask."""
    try:
        parent = psutil.Process(server.pid)
        processes = list(reversed(parent.children(recursive=True))) + [parent]
    except psutil.NoSuchProcess:
        server.poll()
        return
    for process in processes:
        try:
            process.terminate()
        except psutil.NoSuchProcess:
            pass
    _, alive = psutil.wait_procs(processes, timeout=10)
    for process in alive:
        try:
            process.kill()
        except psutil.NoSuchProcess:
            pass
    psutil.wait_procs(alive, timeout=5)
    server.wait(timeout=5)


def main():
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        port = listener.getsockname()[1]
    host = f'http://127.0.0.1:{port}'
    output = ROOT / 'reports' / 'load'
    output.mkdir(parents=True, exist_ok=True)
    environment = dict(os.environ)
    environment['APP_ADMIN_PASSWORD'] = secrets.token_urlsafe(24) + 'Aa1'
    environment['LOAD_PASSWORD'] = environment['APP_ADMIN_PASSWORD']
    environment['LOAD_LOGIN'] = 'admin'
    environment['APP_PORT'] = str(port)
    environment['PYTHONUNBUFFERED'] = '1'
    with tempfile.TemporaryDirectory(prefix='license-load-') as directory:
        environment['APP_DATABASE'] = str(Path(directory) / 'load.sqlite3')
        with (output / 'server.log').open('w', encoding='utf-8') as log:
            server = subprocess.Popen([sys.executable, str(ROOT / 'app.py')], cwd=ROOT, env=environment,
                                      stdout=log, stderr=subprocess.STDOUT)
            try:
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline:
                    if server.poll() is not None:
                        raise RuntimeError('Test server exited; see reports/load/server.log')
                    try:
                        if requests.get(host + '/api/health', timeout=1).status_code == 200:
                            break
                    except requests.RequestException:
                        pass
                    time.sleep(0.2)
                else:
                    raise RuntimeError('Test server did not start in 30 seconds')
                command = [sys.executable, str(ROOT / 'scripts' / 'run_load.py'), '--host', host,
                           '--server-pid', str(server.pid)]
                if '--quick' in sys.argv:
                    command.append('--quick')
                return subprocess.run(command, cwd=ROOT, env=environment, check=False).returncode
            finally:
                stop_server_tree(server)


if __name__ == '__main__':
    raise SystemExit(main())
