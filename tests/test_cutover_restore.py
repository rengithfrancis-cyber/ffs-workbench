"""0.99.28 (Codex review R-44): the cutover copy tasks of deploy/aws/cutover, run for real against PostgreSQL. The dump and restore
scripts are taken verbatim from main.tf and executed with bash, psql, pg_dump and pg_restore on two scratch databases: a seeded
workspace copies with identical per-table fingerprints and opens in the application; a second restore into the now non-empty
target is refused; a damaged dump fails inside one transaction and leaves the target empty. Runs only with FFS_TEST_DATABASE_URL
and the PostgreSQL client tools on PATH; CI's PostgreSQL job provides both and sets FFS_REQUIRE_PG_TOOLS, so it cannot skip there."""
import os
import re
import runpy
import shutil
import subprocess
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from backend.storage import Store

ROOT = Path(__file__).resolve().parents[1]
URL = os.environ.get('FFS_TEST_DATABASE_URL')
TOOLS = ('bash', 'psql', 'pg_dump', 'pg_restore', 'sha256sum', 'cmp')
MAIN = (ROOT/'deploy/aws/cutover/main.tf').read_text()


def script(name, work):
    """A task script from main.tf with its Terraform interpolation resolved and /work moved to a scratch directory."""
    body = re.search(rf'{name}\s+= <<-EOT\n(.*?)\n\s*EOT\n', MAIN, re.S).group(1)
    psql = re.search(r'psql\s+= "(.*)"\n', MAIN).group(1).replace('\\"', '"')
    return '\n'.join(line.strip() for line in body.replace('${local.psql}', psql).replace('/work/', f'{work}/').splitlines())


def database_url(name):
    parts = urllib.parse.urlsplit(URL)
    return urllib.parse.urlunsplit(parts._replace(path='/' + name))


def environment(url):
    from psycopg.conninfo import conninfo_to_dict   # imported here: the SQLite-only runs need not have psycopg
    info = conninfo_to_dict(url)
    env = dict(os.environ, FINGERPRINT_SQL=(ROOT/'deploy/aws/cutover/fingerprint.sql').read_text())
    for key, var in (('host', 'PGHOST'), ('port', 'PGPORT'), ('dbname', 'PGDATABASE'), ('user', 'PGUSER'), ('password', 'PGPASSWORD')):
        if info.get(key):
            env[var] = str(info[key])
    return env


@unittest.skipUnless(URL and (os.environ.get('FFS_REQUIRE_PG_TOOLS') or all(shutil.which(t) for t in TOOLS)),
                     'needs FFS_TEST_DATABASE_URL and the PostgreSQL client tools')
class CutoverRestoreTests(unittest.TestCase):
    def setUp(self):
        missing = [t for t in TOOLS if not shutil.which(t)]
        self.assertEqual(missing, [], 'FFS_REQUIRE_PG_TOOLS is set (CI) but these tools are missing')
        self.tmp = tempfile.TemporaryDirectory()
        self.names = []

    def tearDown(self):
        for name in self.names:
            self.admin(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
        self.tmp.cleanup()

    def admin(self, sql):
        subprocess.run(['psql', '-X', '-q', '-v', 'ON_ERROR_STOP=1', '-c', sql], env=environment(URL), check=True, capture_output=True)

    def database(self):
        name = 'cutover_' + uuid4().hex[:12]
        self.admin(f'CREATE DATABASE "{name}"')
        self.names.append(name)
        return database_url(name)

    def run_task(self, name, url, work):
        return subprocess.run(['bash', '-c', script(name, work)], env=environment(url), capture_output=True, text=True)

    def tables(self, url):
        out = subprocess.run(['psql', '-X', '-At', '-c', "SELECT count(*) FROM information_schema.tables WHERE table_schema NOT IN ('pg_catalog', 'information_schema')"],
                             env=environment(url), check=True, capture_output=True, text=True)
        return int(out.stdout)

    def test_copy_is_exact_refuses_a_used_target_and_is_all_or_nothing(self):
        work = Path(self.tmp.name)/'work'
        work.mkdir()
        source, target = self.database(), self.database()
        lite = Path(self.tmp.name)/'demo.sqlite'
        with patch.object(Store, '__init__', getattr(Store.__init__, '__wrapped__', Store.__init__)):
            runpy.run_path(str(ROOT/'scripts/seed_demo_workspace.py'))['seed'](lite)
        runpy.run_path(str(ROOT/'scripts/migrate_sqlite_to_postgres.py'))['migrate'](lite, source)

        dump = self.run_task('dump_script', source, work)
        self.assertEqual(dump.returncode, 0, dump.stdout + dump.stderr)
        restore = self.run_task('restore_script', target, work)
        self.assertEqual(restore.returncode, 0, restore.stdout + restore.stderr)
        self.assertIn('Restore complete', restore.stdout)
        fingerprint = (work/'source.fingerprint').read_text()
        self.assertEqual((work/'target.fingerprint').read_text(), fingerprint)
        counts = dict(line.split()[:2] for line in fingerprint.splitlines())
        self.assertGreater(int(counts['public.assessments']), 0)
        self.assertIn('public.ffs_meta', counts)
        # The restored workspace opens in the application and reads the same records.
        self.assertEqual(len(Store(target).list()), len(Store(source).list()))

        again = self.run_task('restore_script', target, work)
        self.assertNotEqual(again.returncode, 0)
        self.assertIn('refusing to restore', again.stdout + again.stderr)

        damaged = Path(self.tmp.name)/'damaged'
        damaged.mkdir()
        data = (work/'workspace.dump').read_bytes()
        (damaged/'workspace.dump').write_bytes(data[:len(data)*3//4])
        (damaged/'source.fingerprint').write_text(fingerprint)
        subprocess.run(f'sha256sum {damaged}/workspace.dump > {damaged}/workspace.dump.sha256', shell=True, check=True)
        empty = self.database()
        failed = self.run_task('restore_script', empty, damaged)
        self.assertNotEqual(failed.returncode, 0)
        self.assertEqual(self.tables(empty), 0, 'a failed restore must leave the target empty')


if __name__ == '__main__':
    unittest.main()
