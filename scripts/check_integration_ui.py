"""Verify that system checks use the same records, session and UI as the project.

Runs against a disposable SQLite database. It never changes instance/.
Requires the optional Playwright package and Chrome/Edge or Playwright Chromium.
"""

from contextlib import closing
import json
from pathlib import Path
import secrets
import sqlite3
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import create_app


def snapshot(database):
    """Compare in memory only; password hashes and session values are never saved."""
    with closing(sqlite3.connect(database)) as connection:
        return {
            table: connection.execute(f'SELECT * FROM {table} ORDER BY 1').fetchall()
            for table in ('licenses', 'installations', 'settings', 'audit_log', 'users', 'sessions')
        }


def sign_in(page, host, password):
    page.goto(host)
    page.locator('#fLogin').fill('admin')
    page.locator('#fPass').fill(password)
    page.locator('#authBtn').click()
    page.locator('#app:not(.hide)').wait_for()


def add_license(page, name):
    page.locator('#n2').click()
    page.locator('#lName').fill(name)
    page.locator('#lType').select_option(label='Бессрочная')
    page.locator('#lTotal').fill('2')
    page.locator('#lPrice').fill('100')
    page.locator('#licenseSubmit').click()
    page.locator('tr').filter(has_text=name).wait_for()


def main():
    output = ROOT / 'reports'
    output.mkdir(exist_ok=True)
    password = secrets.token_urlsafe(24) + 'Aa1'
    checks = []
    errors = []
    result = {'status': 'running', 'checks': checks, 'javascript_errors': errors}
    with tempfile.TemporaryDirectory(prefix='license-integrated-ui-') as directory:
        database = str(Path(directory) / 'project.sqlite3')
        app = create_app({'DATABASE': database, 'ADMIN_PASSWORD': password})
        server = make_server('127.0.0.1', 0, app, threaded=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as playwright:
                candidates = [Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe'),
                              Path(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')]
                executable = next((str(path) for path in candidates if path.exists()), None)
                browser = playwright.chromium.launch(headless=True, executable_path=executable)
                context = browser.new_context(viewport={'width': 1440, 'height': 1000})
                page = context.new_page()
                page.on('pageerror', lambda error: errors.append(str(error)))
                sign_in(page, f'http://127.0.0.1:{server.server_port}/', password)
                expect(page.get_by_test_id('home-quality-widget')).to_be_visible()
                page.screenshot(path=str(output / 'integration-home.png'), full_page=True)
                checks.append('Existing home page contains the system status widget')

                page.locator('#n6').click()
                expect(page.get_by_test_id('quality-current-license-count')).to_have_text('4')
                expect(page.get_by_test_id('quality-current-install-count')).to_have_text('6')
                add_license(page, 'Integrated project record')
                page.locator('#n6').click()
                expect(page.get_by_test_id('quality-current-license-count')).to_have_text('5')
                expect(page.get_by_test_id('quality-current-install-count')).to_have_text('6')
                checks.append('Checks reflect a license created in the existing inventory page')

                before = snapshot(database)
                page.get_by_test_id('quality-run-checks').click()
                expect(page.get_by_test_id('quality-api-row')).to_have_count(6)
                expect(page.get_by_test_id('quality-run-checks')).to_be_enabled()
                for row in page.get_by_test_id('quality-api-row').all():
                    expect(row).to_have_attribute('data-status', 'passed')
                    assert row.get_attribute('data-expected') == row.get_attribute('data-actual')
                assert snapshot(database) == before, 'Live checks changed project data or session records'
                expect(page.locator('#app:not(.hide)')).to_be_visible()
                checks.append('Six live HTTP checks pass without modifying records or signing out')

                expect(page.get_by_test_id('quality-load-row')).to_have_count(4)
                audit = page.locator('[data-testid="quality-audit-row"][data-action="create"][data-resource="license"]')
                expect(audit.first).to_be_visible()
                checks.append('Actual saved load results and current CRUD audit appear inside the project')
                page.locator('#serverNotice:not(.visible)').wait_for(state='attached')
                page.evaluate('window.scrollTo(0, 0)')
                page.screenshot(path=str(output / 'integration-quality.png'), full_page=True)

                if (ROOT / 'lab8-report.html').exists():
                    pages_before = len(context.pages)
                    page.get_by_test_id('quality-report-toggle').click()
                    frame = page.get_by_test_id('quality-report-frame')
                    expect(frame).to_be_visible()
                    expect(page.frame_locator('[data-testid="quality-report-frame"]').locator('h1')).to_have_text('Лабораторная работа №8')
                    assert len(context.pages) == pages_before, 'Report opened outside the current application'
                    page.screenshot(path=str(output / 'integration-inline-report.png'))
                    checks.append('Report opens inline while the project navigation and session stay active')

                page.set_viewport_size({'width': 390, 'height': 844})
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Mobile overflow'
                page.evaluate('window.scrollTo(0, 0)')
                page.screenshot(path=str(output / 'integration-mobile.png'), full_page=True)
                checks.append('Integrated system checks render at a 390-pixel viewport')

                page.locator('#n2').click()
                page.once('dialog', lambda dialog: dialog.accept())
                row = page.locator('tr').filter(has_text='Integrated project record')
                row.get_by_role('button', name='Удалить', exact=True).click()
                row.wait_for(state='detached')
                page.locator('#n6').click()
                expect(page.get_by_test_id('quality-current-license-count')).to_have_text('4')
                checks.append('Deleting the inventory record updates the same live count')

                page.locator('#userName').locator('..').locator('a').click()
                page.locator('#auth:not(.hide)').wait_for()
                page.locator('#bReg').click()
                page.locator('#fName').fill('Integrated viewer')
                page.locator('#fLogin').fill('integrated_reader')
                page.locator('#fPass').fill(password)
                page.locator('#fPass2').fill(password)
                page.locator('#authBtn').click()
                page.locator('#app:not(.hide)').wait_for()
                page.locator('#n6').click()
                expect(page.get_by_test_id('quality-current-license-count')).to_have_text('4')
                expect(page.get_by_test_id('quality-audit-row')).to_have_count(0)
                page.get_by_test_id('quality-run-checks').click()
                expect(page.get_by_test_id('quality-api-row')).to_have_count(6)
                expect(page.get_by_test_id('quality-run-checks')).to_be_enabled()
                for row in page.get_by_test_id('quality-api-row').all():
                    expect(row).to_have_attribute('data-status', 'passed')
                checks.append('Viewer can check shared records while administrator audit stays hidden')

                offline = context.new_page()
                offline.on('pageerror', lambda error: errors.append(str(error)))
                offline.goto((ROOT / 'Учёт лицензий ПО — Кафедра.html').as_uri())
                offline.locator('#fLogin').fill('admin')
                offline.locator('#fPass').fill('1234')
                offline.locator('#authBtn').click()
                offline.locator('#app:not(.hide)').wait_for()
                add_license(offline, 'Offline integrated record')
                offline.locator('#n6').click()
                expect(offline.get_by_test_id('quality-current-license-count')).to_have_text('5')
                expect(offline.get_by_test_id('quality-current-install-count')).to_have_text('6')
                expect(offline.get_by_test_id('quality-run-checks')).to_be_disabled()
                expect(offline.locator('.quality-check[data-check]')).to_have_count(3)
                expect(offline.locator('.quality-check[data-check="license_data"] small')).to_contain_text('5')
                checks.append('Original file entry point checks its actual browser records')
                assert not errors, 'JavaScript errors occurred'
                browser.close()
            result['status'] = 'passed'
        except Exception as error:
            result['status'] = 'failed'
            result['failure'] = str(error)
            raise
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
            (output / 'integration-ui-results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
