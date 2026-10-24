"""Isolated process used only by the desktop browser verification suite."""
import argparse
import json
import os
from pathlib import Path
import socket
import sys


def checked_database(raw_path):
    path = Path(raw_path).resolve()
    if path.name != 'browser.sqlite' or not path.parent.name.startswith('ffs-browser-test-'):
        raise ValueError('Browser tests require an isolated ffs-browser-test-* directory and browser.sqlite database.')
    return path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--database', required=True)
    parser.add_argument('--access', choices=('local', 'accounts'), default='local')
    parser.add_argument('--admin', help='accounts mode: provision this first administrator (password from FFS_ADMIN_PASSWORD)')
    parser.add_argument('--admin-role', default='approver', help="the first account's role set (0.99.32: 'approver,administrator' to create accounts)")
    args = parser.parse_args()
    database = checked_database(args.database)
    # Set before importing backend.app, whose default application also reads this variable.
    os.environ['FFS_DB_PATH'] = str(database)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import uvicorn
    from backend.app import create_app
    app = create_app(database, access=args.access)
    if args.admin:
        from backend.identity import hash_password
        from backend.storage import Store
        Store(database).create_first_user(args.admin, 'Test administrator', args.admin_role, hash_password(os.environ['FFS_ADMIN_PASSWORD']))
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
        print('FFS_BROWSER_SERVER='+json.dumps({'url': f'http://127.0.0.1:{port}'}), flush=True)
        server = uvicorn.Server(uvicorn.Config(app, log_level='warning'))
        server.run(sockets=[sock])


if __name__ == '__main__':
    main()
