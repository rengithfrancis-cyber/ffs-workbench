"""Freeze an increment's evidence manifest (docs/evidence/<name>.json).

    python3 scripts/freeze_manifest.py <config.json>

The config names: work (the .work/verification/<name> folder for the snapshot, patch and copied logs), base_manifest (the previous
manifest), output (the new manifest; an existing manifest is never overwritten), logs (a folder with python-tests.log,
javascript-tests.log, contracts.log, contracts.status and browser-run.log), new_files, removed_files, new_version_keys,
inventory_changed, scope, authorship and known_limits; optionally extra_checks (recorded as given) and extra_logs ({check: log file
in the logs folder}, copied and hashed, with unittest counts read from the log; 0.97.2). The browser results are read from test-results/results.json.

The tracked file set is the previous manifest's files plus new_files minus removed_files. Each file is hashed and copied to the
snapshot, and changes.patch is the diff against the previous snapshot. Versions come from backend.app.development_versions().

Moved into the repository in 0.96.1 (it was a working script outside the repository through 0.96.0). Two corrections from the
enterprise review: the Python check records tests run, passed and skipped separately (the earlier manifests recorded the number run
as "passed"), and the inventory statuses are counted from implementation_status and qualification_status (the earlier manifests
read a field that does not exist and recorded every status as null). Earlier manifests stay as they were frozen.
"""
import base64
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
RENAME = {'application': 'application_version', 'engine': 'engine_version', 'applicability_register': 'applicability_register_version',
          'study': 'study_version', 'archive': 'archive_version'}


def unittest_skipped(log):
    """Skipped tests from a unittest summary such as 'OK (skipped=5)' or 'OK (skipped=2, expected failures=1)'."""
    m = re.search(r'^OK \(([^)]*)\)', log, re.M)
    n = re.search(r'\bskipped=(\d+)', m.group(1)) if m else None
    return int(n.group(1)) if n else 0


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def browser_counts(results):
    errors = empty = 0

    def walk(suite):
        nonlocal errors, empty
        for child in suite.get('suites', []):
            walk(child)
        for spec in suite.get('specs', []):
            for test in spec.get('tests', []):
                for run in test.get('results', []):
                    for attachment in run.get('attachments', []):
                        if attachment.get('name') == 'browser-errors':
                            body = json.loads(base64.b64decode(attachment['body']).decode()) if attachment.get('body') else None
                            errors += 1
                            empty += body == []
    for suite in results['suites']:
        walk(suite)
    return errors, empty


def main(config_path):
    cfg = json.loads(Path(config_path).read_text())
    output = ROOT/cfg['output']
    if output.exists():
        sys.exit(f'{output} exists; frozen manifests are never overwritten.')
    # 0.99.45 (Codex R-69, EDR-H86): the validation record lists every frozen manifest and is hashed into this one, so it must already list
    # the manifest being frozen; otherwise the committed record is stale the moment the manifest is written.
    sys.path.insert(0, str(ROOT/'scripts'))
    import build_validation_records
    if build_validation_records.build([output.name]) != (ROOT/'docs/ANNEX9A_VALIDATION_RECORDS.md').read_text():
        sys.exit(f'docs/ANNEX9A_VALIDATION_RECORDS.md does not list {output.name}: run '
                 f'python3 scripts/build_validation_records.py --pending {output.name} first.')
    work, logs = ROOT/cfg['work'], Path(cfg['logs'])
    base = json.loads((ROOT/cfg['base_manifest']).read_text())
    work.mkdir(parents=True, exist_ok=True)
    (work/'freeze-config.json').write_text(json.dumps(cfg, indent=1))

    removed = set(cfg.get('removed_files', []))
    unknown_removed = removed - set(base['source_hashes'])
    assert not unknown_removed, f'removed files not in the base manifest: {sorted(unknown_removed)}'
    assert not [f for f in removed if (ROOT/f).exists()], 'a removed file still exists'
    files = sorted((set(base['source_hashes']) | set(cfg['new_files'])) - removed)
    missing = [f for f in files if not (ROOT/f).exists()]
    assert not missing, f'tracked files missing (list them in removed_files): {missing}'
    hashes = {f: sha(ROOT/f) for f in files}
    changed = sorted(f for f in files if base['source_hashes'].get(f) != hashes[f])
    assert set(cfg['new_files']) <= set(changed)

    snapshot = work/'source'
    if snapshot.exists():
        shutil.rmtree(snapshot)
    for f in files:
        target = snapshot/f
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT/f, target)
    before_root = ROOT/base['source_snapshot']
    patch = []
    for f in changed + sorted(removed):
        before, after = before_root/f, ROOT/f
        diff = subprocess.run(['diff', '-u', '--label', f'before/{f}', '--label', f'after/{f}',
                               str(before) if before.exists() else '/dev/null', str(after) if after.exists() else '/dev/null'],
                              capture_output=True, text=True)
        patch.append(diff.stdout)
    (work/'changes.patch').write_text(''.join(patch))

    sys.path.insert(0, str(ROOT))
    os.environ.setdefault('FFS_DB_PATH', str(work/'versions-bootstrap.sqlite'))
    from backend.app import development_versions
    keep = set(base) | set(cfg.get('new_version_keys', []))
    versions = {RENAME.get(k, k): v for k, v in development_versions().items() if k in keep or RENAME.get(k, k) in keep}
    inventory_json = json.loads((ROOT/'backend/ffs/data/coverage_2021.json').read_bytes())
    versions.setdefault('inventory_version', inventory_json.get('version'))
    missing_versions = [k for k in base if k.endswith(('_version', '_template', '_calculator', '_record')) and k not in versions
                        and k not in ('application_version',)]
    entries = inventory_json['entries']
    inventory = {'sha256': sha(ROOT/'backend/ffs/data/coverage_2021.json'), 'entries': len(entries),
                 'statuses': dict(Counter(e['implementation_status'] for e in entries)),
                 'qualification_statuses': dict(Counter(e['qualification_status'] for e in entries))}
    assert inventory['sha256'] == base['inventory']['sha256'] or cfg.get('inventory_changed'), 'inventory changed unexpectedly'

    python_log = (logs/'python-tests.log').read_text()
    ran = re.search(r'^Ran (\d+) tests?\b', python_log, re.M)
    assert ran and re.search(r'^OK\b', python_log, re.M), 'the Python log does not end OK'
    skipped = unittest_skipped(python_log)
    js_log = (logs/'javascript-tests.log').read_text()
    js_pass = re.search(r'^# pass (\d+)', js_log, re.M)
    assert js_pass and re.search(r'^# fail 0', js_log, re.M), 'JavaScript log'
    contracts = (logs/'contracts.status').read_text().strip()
    results = json.loads((ROOT/'test-results/results.json').read_text())
    errors, empty = browser_counts(results)
    stats = results['stats']
    assert stats['unexpected'] == 0 and stats['flaky'] == 0 and stats['skipped'] == 0 and errors == empty == stats['expected'], \
        (stats, errors, empty)
    for name in ('python-tests.log', 'javascript-tests.log', 'contracts.log', 'browser-run.log'):
        shutil.copy2(logs/name, work/name)
    shutil.copy2(ROOT/'test-results/results.json', work/'browser-results.json')
    checks = {'python': {'run': int(ran.group(1)), 'passed': int(ran.group(1)) - skipped, 'skipped': skipped,
                         'log': f"{cfg['work']}/python-tests.log"},
              'javascript': {'passed': int(js_pass.group(1)), 'log': f"{cfg['work']}/javascript-tests.log"},
              'frontend_api_contracts': {'status': contracts, 'log': f"{cfg['work']}/contracts.log"},
              'browser': {'browser_error_logs_empty': empty, 'log': f"{cfg['work']}/browser-run.log", 'start': stats['startTime'],
                          'expected': stats['expected'], 'skipped': stats['skipped'], 'unexpected': stats['unexpected'],
                          'flaky': stats['flaky'], 'results': f"{cfg['work']}/browser-results.json"}}
    checks.update(cfg.get('extra_checks', {}))
    # 0.97.2 (Codex review R-05): every further claimed check keeps its log in the verification folder, with its hash; a unittest
    # log also has its counts read from it rather than typed in.
    for key, name in cfg.get('extra_logs', {}).items():
        shutil.copy2(logs/name, work/name)
        text = (logs/name).read_text()
        entry = {**checks.get(key, {}), 'log': f"{cfg['work']}/{name}", 'log_sha256': sha(work/name)}
        if (ran_extra := re.search(r'^Ran (\d+) tests?\b', text, re.M)):
            assert re.search(r'^OK\b', text, re.M), f'{name} does not end OK'
            skipped_extra = unittest_skipped(text)
            entry.update(run=int(ran_extra.group(1)), passed=int(ran_extra.group(1)) - skipped_extra, skipped=skipped_extra)
        checks[key] = entry
    pdf = dict(base['source_pdf'])
    pdf['sha256'] = sha(ROOT/pdf['path']) if (ROOT/pdf['path']).exists() else pdf['sha256']
    manifest = {'captured_at_utc': datetime.now(timezone.utc).isoformat(), **versions,
                'scope': cfg['scope'], 'authorship': cfg['authorship'], 'base_manifest': cfg['base_manifest'],
                'source_snapshot': f"{cfg['work']}/source", 'patch': f"{cfg['work']}/changes.patch",
                'source_count': len(files), 'source_hashes': hashes, 'changed_files': changed, 'new_files': cfg['new_files'],
                'removed_files': sorted(removed), 'source_pdf': pdf,
                'datasets': {k: sha(ROOT/k) for k in base['datasets']}, 'inventory': inventory, 'checks': checks,
                'known_limits': cfg['known_limits']}
    output.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps({'files': len(files), 'changed': changed, 'removed': sorted(removed), 'checks': checks,
                      'versions_not_found': missing_versions}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
