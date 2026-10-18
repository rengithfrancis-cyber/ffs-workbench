"""Database connections (0.93.0, EDR-H28): SQLite for a local workspace, PostgreSQL for a shared or production one.

The Store writes its SQL once, in the SQLite dialect it has always used. A PostgreSQL connection translates the few differences
at execution: `?` placeholders become `%s`, `BEGIN IMMEDIATE` (SQLite's single-writer lock) becomes one transaction-scoped advisory
lock so writers serialise exactly as before, and a plain `BEGIN` (a consistent count-and-page snapshot) becomes a REPEATABLE READ
transaction. Payloads stay TEXT in both, so a record's stored JSON is byte-for-byte what was saved."""
import threading
from contextlib import contextmanager

WRITER_LOCK = 579_000_001   # pg_advisory_xact_lock key shared by every writer of a workspace
POOL_MAX = 10
_pools = {}
_pools_lock = threading.Lock()


def is_postgres_url(target):
    return isinstance(target, str) and target.split('://', 1)[0] in ('postgres', 'postgresql')


def redact(url):
    """The URL without its password, for logs and the workspace panel."""
    scheme, _, rest = url.partition('://')
    creds, at, host = rest.rpartition('@')
    return f'{scheme}://{creds.split(":", 1)[0]}@{host}' if at else url


def with_password(url, password):
    """Insert a separately supplied password into a URL that names only the user (0.93.1; AWS Secrets Manager)."""
    from urllib.parse import quote
    scheme, _, rest = url.partition('://')
    user, at, host = rest.partition('@')
    if not at or ':' in user:
        raise RuntimeError('With FFS_DATABASE_PASSWORD, FFS_DATABASE_URL must name the user without a password (postgresql://user@host/db).')
    return f'{scheme}://{user}:{quote(password, safe="")}@{host}'


class Row:
    """A result row readable by position and by column name, and convertible with dict() — the sqlite3.Row contract."""
    __slots__ = ('_names', '_values')

    def __init__(self, names, values):
        self._names, self._values = names, tuple(values)

    def __getitem__(self, key):
        return self._values[key] if isinstance(key, int) else self._values[self._names.index(key)]

    def keys(self):
        return list(self._names)

    def __iter__(self):
        return iter(self._values)

    def __len__(self):
        return len(self._values)


def _row_factory(cursor):
    names = [c.name for c in cursor.description] if cursor.description else []
    return lambda values: Row(names, values)


class PostgresConnection:
    """The subset of the sqlite3 connection interface the Store uses, over one psycopg connection in one transaction."""

    def __init__(self, conn):
        self.conn = conn

    def execute(self, sql, params=None):
        statement = sql.strip()
        if statement == 'BEGIN IMMEDIATE':
            return self.conn.execute('SELECT pg_advisory_xact_lock(%s)', (WRITER_LOCK,))
        if statement == 'BEGIN':
            return self.conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
        if not params:
            return self.conn.execute(sql)
        return self.conn.execute(sql.replace('%', '%%').replace('?', '%s'), tuple(params))


def _pool(url):
    from psycopg_pool import ConnectionPool
    with _pools_lock:
        if url not in _pools:
            _pools[url] = ConnectionPool(url, min_size=1, max_size=POOL_MAX, kwargs={'row_factory': _row_factory}, open=True)
        return _pools[url]


@contextmanager
def postgres_connection(url, schema=None):
    """One transaction: committed when the block succeeds, rolled back when it raises."""
    with _pool(url).connection() as conn:
        if schema:
            # search_path is set outside the transaction so the first statement inside may still be SET TRANSACTION.
            conn.autocommit = True
            conn.execute('SELECT set_config(%s, %s, false)', ('search_path', schema))
            conn.autocommit = False
        try:
            yield PostgresConnection(conn)
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            if schema:
                conn.autocommit = True
                conn.execute("SELECT set_config('search_path', '\"$user\", public', false)")
                conn.autocommit = False


def close_pools():
    with _pools_lock:
        for pool in _pools.values():
            pool.close()
        _pools.clear()
