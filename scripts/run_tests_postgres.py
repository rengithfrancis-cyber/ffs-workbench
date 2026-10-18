"""Run the Python test suite against PostgreSQL (0.93.0, EDR-H28).

Every Store the tests open on a temporary SQLite path is opened instead on FFS_TEST_DATABASE_URL, in its own PostgreSQL schema named
from that path, so each test still starts from an empty workspace and reopening the same path reopens the same workspace. Tests that
inspect the SQLite file itself are skipped in this mode; tests/test_postgres.py covers the PostgreSQL equivalents.

    FFS_TEST_DATABASE_URL=postgresql://user:pass@host/db python3 scripts/run_tests_postgres.py
"""
import hashlib
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    url = os.environ.get('FFS_TEST_DATABASE_URL')
    if not url:
        sys.exit('Set FFS_TEST_DATABASE_URL to a PostgreSQL database the tests may create schemas in.')
    os.environ['FFS_TEST_POSTGRES'] = '1'
    from backend import storage
    from backend.db import is_postgres_url
    original = storage.Store.__init__

    def redirected(self, path, schema=None):
        if is_postgres_url(str(path)):
            return original(self, path, schema)
        name = 't_' + hashlib.sha256(str(Path(path).resolve()).encode()).hexdigest()[:20]
        return original(self, url, name)

    redirected.__wrapped__ = original
    storage.Store.__init__ = redirected
    suite = unittest.defaultTestLoader.discover(str(ROOT/'tests'), pattern=sys.argv[1] if len(sys.argv) > 1 else 'test_*.py')
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    with storage.Store(url).connect() as db:   # drop the per-test schemas, one transaction each
        names = [r[0] for r in db.execute("SELECT nspname FROM pg_namespace WHERE nspname ~ '^(t_[0-9a-f]{20}|tp_[0-9a-f]{16})$'").fetchall()]
    for name in names:
        with storage.Store(url).connect() as db:
            db.execute(f'DROP SCHEMA "{name}" CASCADE')
    sys.exit(0 if result.wasSuccessful() else 1)


if __name__ == '__main__':
    main()
