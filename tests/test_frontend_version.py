"""0.99.59 (EDR-H96): the page knows the version it was built with, every reply names the version the server runs, and the page and its
scripts are revalidated on every load, so a browser tab left open across a deployment can tell it is stale and a plain reload updates it."""
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app import APP_VERSION, create_app

ROOT = Path(__file__).resolve().parents[1]


class FrontendVersionTests(unittest.TestCase):
    def test_the_page_version_is_the_application_version(self):
        js = (ROOT / 'web' / 'app.js').read_text()
        found = re.search(r"^const FRONTEND_VERSION='([^']+)';", js, re.M)
        self.assertIsNotNone(found, 'web/app.js must declare FRONTEND_VERSION')
        self.assertEqual(found.group(1), APP_VERSION, 'bump FRONTEND_VERSION in web/app.js with APP_VERSION')

    def test_every_reply_names_the_version_and_the_page_revalidates(self):
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp) / 'w.sqlite'))
            for path in ('/', '/index.html', '/app.js', '/styles.css', '/study-plots.mjs'):
                reply = client.get(path)
                self.assertEqual(reply.status_code, 200, path)
                self.assertEqual(reply.headers['x-ffs-version'], APP_VERSION, path)
                self.assertEqual(reply.headers['cache-control'], 'no-cache', path)      # revalidate every load; ETag answers 304
            health = client.get('/api/health')
            self.assertEqual((health.status_code, health.headers['x-ffs-version']), (200, APP_VERSION))
            self.assertNotEqual(health.headers.get('cache-control'), 'no-cache')      # API replies keep their own cache policy
            ready = client.get('/api/ready')
            self.assertEqual((ready.headers['x-ffs-version'], ready.headers['cache-control']), (APP_VERSION, 'no-store'))
            self.assertEqual(client.get('/api/no-such-route').headers['x-ffs-version'], APP_VERSION)

    def test_a_refused_reply_in_accounts_mode_still_names_the_version(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'FFS_ACCESS': 'accounts', 'FFS_MODE': 'production'}):
            client = TestClient(create_app(Path(tmp) / 'w.sqlite'))
            refused = client.get('/api/projects')
            self.assertEqual(refused.status_code, 401)
            self.assertEqual(refused.headers['x-ffs-version'], APP_VERSION)
            page = client.get('/')
            self.assertEqual((page.status_code, page.headers['cache-control']), (200, 'no-cache'))


if __name__ == '__main__':
    unittest.main()
