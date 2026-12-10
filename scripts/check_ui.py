"""Browser smoke checks using an isolated SQLite database and real UI actions.

Optional tool: pip install playwright; python -m playwright install chromium.
Uses installed Chrome/Edge first, or the Playwright Chromium download.
"""

from pathlib import Path
import json
import secrets
import sys
import tempfile
import threading

from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import create_app


def main():
    output = ROOT / 'reports'
    output.mkdir(exist_ok=True)
    password = secrets.token_urlsafe(20) + 'Aa1'
    checks = []
    with tempfile.TemporaryDirectory(prefix='license-ui-') as directory:
        app = create_app({'DATABASE': str(Path(directory) / 'ui.sqlite3'), 'ADMIN_PASSWORD': password})
        server = make_server('127.0.0.1', 0, app, threaded=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as playwright:
                candidates = [Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe'),
                              Path(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')]
                executable = next((str(path) for path in candidates if path.exists()), None)
                browser = playwright.chromium.launch(headless=True, executable_path=executable)
                page = browser.new_page(viewport={'width': 1440, 'height': 1000}, device_scale_factor=1)
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto(f'http://127.0.0.1:{server.server_port}/')
                page.locator('#fLogin').fill('admin')
                page.locator('#fPass').fill(password)
                page.locator('#authBtn').click()
                page.locator('#app:not(.hide)').wait_for()
                checks.append('Admin signs in through UI')
                page.locator('#n2').click()
                page.locator('#lName').fill('Browser Lab 8')
                page.locator('#lType').select_option(label='Бессрочная')
                page.locator('#lTotal').fill('3')
                page.locator('#lPrice').fill('1000')
                page.locator('#licenseSubmit').click()
                row = page.locator('tr').filter(has_text='Browser Lab 8')
                row.wait_for()
                checks.append('UI creates license via API and SQLite')
                page.reload()
                page.locator('#app:not(.hide)').wait_for()
                page.locator('#n2').click()
                row = page.locator('tr').filter(has_text='Browser Lab 8')
                row.wait_for()
                row.get_by_role('button', name='Изменить', exact=True).click()
                page.locator('#lTotal').fill('4')
                page.locator('#licenseSubmit').click()
                expect(row).to_contain_text('0 / 4')
                checks.append('Session and persisted record survive reload; edit works')
                page.once('dialog', lambda dialog: dialog.accept())
                row.get_by_role('button', name='Удалить', exact=True).click()
                row.wait_for(state='detached')
                checks.append('UI deletes license')
                page.locator('#n1').click()
                preference = page.locator('input[onchange^="db.warnDays"]')
                preference.fill('45')
                preference.dispatch_event('change')
                preference = page.locator('input[onchange^="db.warnDays"]')
                preference.fill('75')
                with page.expect_response(lambda response: response.url.endswith('/api/settings') and response.request.method == 'PUT' and response.request.post_data_json.get('warnDays') == 75):
                    preference.dispatch_event('change')
                page.reload()
                page.locator('#app:not(.hide)').wait_for()
                page.locator('#n1').click()
                expect(page.locator('input[onchange^="db.warnDays"]')).to_have_value('75')
                checks.append('Queued settings changes persist the latest value')
                escaped = page.evaluate('esc(\'<img src=x onerror="window.labInjected=1">\')')
                assert '<img' not in escaped
                exported = page.evaluate('csvCell("  =1+1;quoted")')
                assert exported.startswith('"\'') and ';' in exported
                checks.append('HTML output escapes markup; CSV neutralizes formula-like cells')
                page.locator('#n6').click()
                assert page.locator('aside .nav.on').count() == 1
                picker = page.locator('#languagePicker select')
                picker.select_option('en')
                expect(page.locator('.lab-hero h1')).to_have_text('System checks')
                picker.select_option('kk')
                expect(page.locator('.lab-hero h1')).to_have_text('Жүйені бақылау')
                picker.select_option('ru')
                expect(page.locator('.lab-hero h1')).to_have_text('Контроль системы')
                checks.append('Lab8 interface switches between Russian, Kazakh and English')
                page.locator('#serverNotice:not(.visible)').wait_for(state='attached')
                page.screenshot(path=str(output / 'lab8-desktop.png'), full_page=True)
                page.set_viewport_size({'width': 390, 'height': 844})
                page.screenshot(path=str(output / 'lab8-mobile.png'), full_page=True)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Mobile overflow'
                checks.append('Lab8 page renders at desktop and mobile widths')
                if (ROOT / 'lab8-report.html').exists():
                    page.get_by_test_id('quality-report-toggle').click()
                    expect(page.frame_locator('[data-testid="quality-report-frame"]').locator('h1')).to_have_text('Лабораторная работа №8')
                    page.get_by_test_id('quality-report-toggle').click()
                    checks.append('Saved report opens inside the current project page')
                page.locator('#userName').locator('..').locator('a').click()
                page.locator('#auth:not(.hide)').wait_for()
                page.locator('#bReg').click()
                page.locator('#fName').fill('Browser reader')
                page.locator('#fLogin').fill('ui_reader')
                page.locator('#fPass').fill(password)
                page.locator('#fPass2').fill(password)
                page.locator('#authBtn').click()
                page.locator('#app:not(.hide)').wait_for()
                page.locator('#n2').click()
                assert not page.locator('#lName').is_visible()
                assert page.locator('button[onclick^="delLicense"]').count() > 0
                assert not page.locator('button[onclick^="delLicense"]').first.is_visible()
                checks.append('Registration produces a viewer; mutation controls hidden')
                offline = browser.new_page()
                offline.on('pageerror', lambda error: errors.append(str(error)))
                offline.goto((ROOT / 'Учёт лицензий ПО — Кафедра.html').as_uri())
                offline.locator('#fLogin').fill('admin')
                offline.locator('#fPass').fill('1234')
                offline.locator('#authBtn').click()
                offline.locator('#app:not(.hide)').wait_for()
                offline.locator('#n6').click()
                expect(offline.get_by_test_id('quality-current-license-count')).to_have_text('4')
                expect(offline.get_by_test_id('quality-run-checks')).to_be_disabled()
                checks.append('Original file:// demo and Lab8 navigation still work')
                if (output / 'tests.html').exists():
                    from fix_pytest_html import fix
                    fix(output / 'tests.html')
                    report = browser.new_page(viewport={'width': 1440, 'height': 1000})
                    report.on('pageerror', lambda error: errors.append(str(error)))
                    report.goto((output / 'tests.html').as_uri())
                    report.locator('.results-table-row').first.wait_for()
                    report.screenshot(path=str(output / 'tests-screenshot.png'), full_page=True)
                    checks.append('Pytest HTML report renders from a Cyrillic file path')
                assert not errors, errors
                browser.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
    result = {'status': 'passed', 'checks': checks, 'javascript_errors': errors}
    (output / 'ui-results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
