"""Fail closed on a broken promotion chain or missing GitHub environment gates.

Read-only. This script never creates environments or changes their protection rules.
"""
import argparse
import json
import os
import subprocess

CELLS = ('alpha', 'beta', 'gamma', 'prod')


def stages(value):
    selected = tuple(value.split(',')) if value else ()
    if selected != CELLS[:len(selected)]:
        raise ValueError('DEPLOY_STAGES must be empty or an ordered prefix of alpha,beta,gamma,prod')
    return selected


def environment_gate(name, document):
    if document.get('name') != name:
        raise ValueError(f'{name}: the GitHub environment must already exist')
    if name == 'prod':
        rules = document.get('protection_rules', [])
        if not any(r.get('type') == 'required_reviewers' and r.get('reviewers') for r in rules):
            raise ValueError('prod: configure required reviewers before enabling deployment; '
                             'a manual workflow start is not an approval gate')


def check(selected, repository, fetch):
    if not repository or repository.count('/') != 1:
        raise ValueError('GITHUB_REPOSITORY must name owner/repository')
    for cell in selected:
        environment_gate(cell, fetch(f'repos/{repository}/environments/{cell}'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stages', required=True)
    parser.add_argument('--check-environments', action='store_true')
    args = parser.parse_args()
    try:
        selected = stages(args.stages)
        if args.check_environments and selected:
            def fetch(path):
                result = subprocess.run(['gh', 'api', path], check=True, text=True, capture_output=True)
                return json.loads(result.stdout)
            check(selected, os.environ.get('GITHUB_REPOSITORY', ''), fetch)
    except (ValueError, subprocess.CalledProcessError) as error:
        # Do not print API response bodies or credentials on a permissions failure.
        detail = str(error) if isinstance(error, ValueError) else 'Cannot read GitHub environment settings; deployment refused'
        parser.exit(1, detail + '\n')
    print('Promotion configuration PASS: ' + (','.join(selected) or 'no cells enabled'))


if __name__ == '__main__':
    main()
