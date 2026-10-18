"""Server-side PDF (0.91.0, EDR-H24): the report HTML printed by headless Chromium — the same engine as the browser's Print / Save
as PDF — so the PDF matches the printed page. No Python dependency is added; a Chromium-based browser must be present."""
import glob
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

PDF_VERSION = '1.0.0'
TIMEOUT_SECONDS = 90


class PdfUnavailable(RuntimeError):
    pass


def find_browser():
    """FFS_PDF_BROWSER, then a Playwright Chromium build, Google Chrome, Chromium, then chromium/google-chrome on PATH."""
    env = os.environ.get('FFS_PDF_BROWSER')
    if env:
        return env if Path(env).exists() else None
    home = Path.home()
    candidates = sorted(glob.glob(str(home/'Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-mac*/headless_shell')), reverse=True)
    candidates += sorted(glob.glob(str(home/'.cache/ms-playwright/chromium_headless_shell-*/chrome-linux*/headless_shell')), reverse=True)
    candidates += ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium']
    candidates += sorted(glob.glob(str(home/'Library/Caches/ms-playwright/chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium')), reverse=True)
    for c in candidates:
        if Path(c).exists():
            return c
    for name in ('chromium', 'chromium-browser', 'google-chrome', 'google-chrome-stable'):
        found = shutil.which(name)
        if found:
            return found
    return None


def html_to_pdf(html):
    """Return the PDF bytes for a self-contained report document."""
    browser = find_browser()
    if browser is None:
        raise PdfUnavailable('No Chromium-based browser was found for server-side PDF. Install Google Chrome or Chromium, or set '
                             'FFS_PDF_BROWSER to its executable; the browser\'s Print / Save as PDF remains available.')
    with tempfile.TemporaryDirectory(prefix='ffs-pdf-') as tmp:
        src, out = Path(tmp)/'report.html', Path(tmp)/'report.pdf'
        src.write_text(html, encoding='utf-8')
        cmd = [browser, '--headless', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--no-pdf-header-footer',
               f'--user-data-dir={Path(tmp)/"profile"}', f'--print-to-pdf={out}', src.as_uri()]
        if os.environ.get('FFS_PDF_NO_SANDBOX') == '1':
            # 0.93.0 (EDR-H28): inside the production container, which is the isolation boundary, Chromium cannot create its
            # own sandbox as the unprivileged user; it only ever renders the server's own report HTML.
            cmd[1:1] = ['--no-sandbox', '--disable-dev-shm-usage']
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=TIMEOUT_SECONDS, check=False)
        except subprocess.TimeoutExpired as exc:
            raise PdfUnavailable(f'The PDF renderer did not finish within {TIMEOUT_SECONDS} s.') from exc
        data = out.read_bytes() if out.exists() else b''
    if not data.startswith(b'%PDF'):
        raise PdfUnavailable('The PDF renderer produced no PDF; the browser\'s Print / Save as PDF remains available.')
    return data
