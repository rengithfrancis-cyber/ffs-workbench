"""Direct access to a test workspace's database, for tests that check what is stored (0.93.0).

Under SQLite this is the file itself. Under scripts/run_tests_postgres.py the same path names a PostgreSQL schema, and these helpers
reach that schema, so the immutability and schema checks run against PostgreSQL too."""
import os
import sqlite3
import unittest
from contextlib import contextmanager

POSTGRES = os.environ.get('FFS_TEST_POSTGRES') == '1'
sqlite_only = unittest.skipIf(POSTGRES, 'builds or inspects a SQLite file directly; tests/test_postgres.py covers PostgreSQL')
if POSTGRES:
    import psycopg
    INTEGRITY = (sqlite3.IntegrityError, psycopg.IntegrityError)
else:
    INTEGRITY = (sqlite3.IntegrityError,)


class _Result:
    def __init__(self, rows):
        self.rows = [tuple(r) for r in rows]

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return self.rows


class _Savepoints:
    """Each statement in its own savepoint, so a refused change does not abort the checks after it (as in SQLite)."""

    def __init__(self, db):
        self.db = db

    def execute(self, sql, params=()):
        with self.db.conn.transaction():
            cursor = self.db.execute(sql, params)
            return _Result(cursor.fetchall() if cursor.description else [])


def _store(path):
    from backend.storage import Store
    return Store(path)


@contextmanager
def raw(path):
    if not POSTGRES:
        db = sqlite3.connect(path)
        try:
            with db:
                yield db
        finally:
            db.close()
        return
    with _store(path).connect() as db:
        yield _Savepoints(db)


def schema_version(db):
    if not POSTGRES:
        return db.execute('PRAGMA user_version').fetchone()[0]
    return int(db.execute("SELECT value FROM ffs_meta WHERE key='schema_version'").fetchone()[0])


def dump(path):
    """(schema version, every row of every table in a stable order)."""
    if not POSTGRES:
        with sqlite3.connect(path) as db:
            return db.execute('PRAGMA user_version').fetchone()[0], '\n'.join(db.iterdump())
    store = _store(path)
    with store.connect() as db:
        tables = [r[0] for r in db.execute('SELECT table_name FROM information_schema.tables WHERE table_schema=? ORDER BY table_name', (store.schema,))]
        lines = [f'{t}: {tuple(r)!r}' for t in tables for r in sorted((tuple(r) for r in db.execute(f'SELECT * FROM {t}').fetchall()), key=repr)]
        version = int(db.execute("SELECT value FROM ffs_meta WHERE key='schema_version'").fetchone()[0])
    return version, '\n'.join(lines)
