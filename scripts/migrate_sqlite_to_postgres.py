"""Copy a SQLite workspace into an empty PostgreSQL workspace, verified row for row (0.93.0, EDR-H28).

    python3 scripts/migrate_sqlite_to_postgres.py --source data/workbench.sqlite --target postgresql://user:pass@host/db

The source is opened read-only and never changed. The target must be empty (its schema is created if missing). Every row of every
table is copied with its stored text unchanged — record payloads, timestamps, ids and audit sequence numbers — in one transaction;
the copy is compared table by table (row count and a SHA-256 over every row) before it commits, and nothing is committed on any
difference. Identity counters continue after the copied rows.
"""
import argparse
import hashlib
import json
import os
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.db import is_postgres_url, redact, with_password  # noqa: E402
from backend.storage import SCHEMA_VERSION, Store  # noqa: E402

# Parents before children, so every foreign key resolves as rows arrive; rowid order keeps a study's source ahead of its copy.
TABLES = ('projects', 'project_archive', 'project_events', 'drafts', 'draft_revisions', 'assessments', 'studies', 'tool_runs',
          'reviews', 'comments', 'users', 'sessions', 'audit_log', 'policies', 'library_items', 'issuances', 'issuance_files',
          'project_members', 'project_visibility')
IDENTITY = {'project_events': 'id', 'audit_log': 'id', 'library_items': 'row_id', 'project_members': 'id', 'project_visibility': 'id'}


def _plain(value):
    """Binary columns (0.99.0 issuance_files.content) hash by their hex so SQLite bytes and PostgreSQL bytea compare equal."""
    return {'__bytes__': bytes(value).hex()} if isinstance(value, (bytes, bytearray, memoryview)) else value


def digest(rows):
    h = hashlib.sha256()
    for row in sorted(json.dumps([_plain(v) for v in r]) for r in rows):
        h.update(row.encode()); h.update(b'\n')
    return h.hexdigest()


def source_rows(src, table):
    columns = [r[1] for r in src.execute(f'PRAGMA table_info({table})')]
    return columns, src.execute(f'SELECT {", ".join(columns)} FROM {table} ORDER BY rowid').fetchall()


def fetch(url, directory):
    """An https URL (e.g. `aws s3 presign`) downloaded to a temporary file, for a copy run inside the cloud (0.93.1)."""
    import urllib.request
    path = Path(directory)/'source.sqlite'
    with urllib.request.urlopen(url, timeout=300) as response, path.open('wb') as out:
        out.write(response.read())
    return path


def migrate(source, target, schema=None):
    if str(source).startswith('https://'):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            return migrate(fetch(str(source), directory), target, schema)
    source = Path(source)
    if not source.is_file():
        raise SystemExit(f'Source workspace not found: {source}')
    if not is_postgres_url(target):
        raise SystemExit('The target must be a postgres:// or postgresql:// URL.')
    src = sqlite3.connect(f'file:{source.resolve()}?mode=ro', uri=True)
    try:
        version = src.execute('PRAGMA user_version').fetchone()[0]
        if version != SCHEMA_VERSION:
            raise SystemExit(f'The source is workspace schema {version}; this release copies schema {SCHEMA_VERSION}. Back the file up, open it '
                             'once with this release (which migrates it), then copy it.')
        store = Store(target, schema=schema)
        report = {'source': str(source), 'target': store.label, 'schema_version': SCHEMA_VERSION, 'tables': {}}
        with store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            occupied = [t for t in TABLES if db.execute(f'SELECT 1 FROM {t} LIMIT 1').fetchone()]
            if occupied:
                raise SystemExit(f'The target workspace is not empty ({", ".join(occupied)}); nothing was copied.')
            for table in TABLES:
                columns, rows = source_rows(src, table)
                target_columns = [r[0] for r in db.execute(
                    'SELECT column_name FROM information_schema.columns WHERE table_name=? AND table_schema=current_schema()', (table,))]
                if set(columns) != set(target_columns):
                    raise SystemExit(f'{table}: source columns {sorted(columns)} differ from target {sorted(target_columns)}.')
                if rows:
                    with db.conn.cursor() as cursor:
                        cursor.executemany(f'INSERT INTO {table} ({", ".join(columns)}) VALUES ({", ".join(["%s"] * len(columns))})',
                                           [tuple(r) for r in rows])
                copied = [tuple(r) for r in db.execute(f'SELECT {", ".join(columns)} FROM {table}').fetchall()]
                expected = {'rows': len(rows), 'sha256': digest(rows)}
                found = {'rows': len(copied), 'sha256': digest(copied)}
                if expected != found:
                    raise SystemExit(f'{table}: the copy differs from the source ({expected} vs {found}); nothing was committed.')
                report['tables'][table] = expected
            for table, column in IDENTITY.items():
                db.execute(f"SELECT setval(pg_get_serial_sequence('{table}', '{column}'), COALESCE((SELECT MAX({column}) FROM {table}), 0) + 1, false)")
    finally:
        src.close()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--source', required=True, help='SQLite workspace file (opened read-only), or an https URL to download it from')
    parser.add_argument('--target', required=True, help="PostgreSQL URL of an empty workspace, or 'environment' for the application's own "
                        "FFS_DATABASE_URL (with FFS_DATABASE_PASSWORD), e.g. inside the production task")
    parser.add_argument('--schema', help='PostgreSQL schema for the tables (default: the database default)')
    args = parser.parse_args()
    target = args.target
    if target == 'environment':
        target = os.environ.get('FFS_DATABASE_URL', '')
        if os.environ.get('FFS_DATABASE_PASSWORD') and target:
            target = with_password(target, os.environ['FFS_DATABASE_PASSWORD'])
    report = migrate(args.source, target, args.schema or os.environ.get('FFS_DATABASE_SCHEMA'))
    report['target'] = redact(report['target'])
    report['source'] = report['source'] if not args.source.startswith('https://') else args.source.split('?', 1)[0]
    print(json.dumps(report, indent=1))
    print(f"Copied {sum(t['rows'] for t in report['tables'].values())} rows in {len(report['tables'])} tables; verified.", file=sys.stderr)


if __name__ == '__main__':
    main()
