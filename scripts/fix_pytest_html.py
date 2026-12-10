"""Keep percent-encoded Cyrillic paths intact in the pytest-html report.

pytest-html 4.2 uses legacy unescape(url.href) before History.pushState.
This double-decodes UTF-8 paths and throws on file:// pages in this workspace.
The URL object's href is already the correct value for pushState.
"""

from pathlib import Path
import sys


def fix(path):
    path = Path(path)
    if not path.exists():
        print(f'No pytest HTML report: {path}')
        return
    original = path.read_text(encoding='utf-8')
    corrected = original.replace('unescape(url.href)', 'url.href')
    if corrected != original:
        path.write_text(corrected, encoding='utf-8')
        print(f'Fixed UTF-8 file URLs in {path}')
    else:
        print(f'UTF-8 report URLs already compatible: {path}')


if __name__ == '__main__':
    fix(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'reports' / 'tests.html')
