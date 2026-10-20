"""Create a workspace's first administrator (an approver) on the server (0.97.0, enterprise review E-01, EDR-H35).

    python3 scripts/create_admin.py --username admin.name --display-name "A. Name"

Run it where the application runs, with the application's database settings (FFS_DATABASE_URL and FFS_DATABASE_PASSWORD, or
FFS_DB_PATH; on AWS as the one-off admin-bootstrap ECS task, docs/DEPLOYMENT.md). The password is read from FFS_ADMIN_PASSWORD
when set, for a non-interactive task that injects it from a secret store (on AWS a Secrets Manager reference, never a literal in a
task override or command line; 0.97.2, review R-03), or prompted for twice. The command refuses when the workspace already has
an account, so it can only bootstrap an empty workspace; further accounts are added by a signed-in approver. The creation is
written to the audit log.
"""
import argparse
import getpass
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

MIN_PASSWORD = 12


def read_password():
    password = os.environ.get('FFS_ADMIN_PASSWORD')
    if password:
        return password
    first = getpass.getpass('Password for the first administrator: ')
    if first != getpass.getpass('Repeat the password: '):
        sys.exit('The passwords do not match.')
    return first


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--username', required=True)
    parser.add_argument('--display-name', required=True)
    parser.add_argument('--database', help='SQLite file (local use); otherwise the deployment settings apply')
    args = parser.parse_args(argv)
    password = read_password()
    if len(password) < MIN_PASSWORD:
        sys.exit(f'Use a password of at least {MIN_PASSWORD} characters.')
    from backend.app import deployment_settings
    from backend.identity import hash_password
    from backend.storage import Store
    settings = deployment_settings()
    store = Store(args.database or settings['database'], schema=None if args.database else settings['schema'])
    try:
        user = store.create_first_user(args.username, args.display_name, 'approver,administrator', hash_password(password))
    except ValueError as exc:
        sys.exit(str(exc))
    operator = {'id': None, 'display_name': 'server provisioning', 'role': 'operator'}
    store.audit(operator, 'administrator_provisioned', 'user', user['id'], {'username': user['username'], 'role': 'approver,administrator',
                                                                             'via': 'scripts/create_admin.py'})
    print(f"Created the first administrator {user['username']} (approver,administrator). Sign in to name the firm's approvers and further accounts.")
    return user


if __name__ == '__main__':
    main()
