"""Re-run a saved record on the current engine and compare (0.91.0, EDR-H25). Nothing is overwritten: the stored record is
read, its stored request is validated and calculated again, and the two results are compared leaf by leaf."""
import math

from .ffs.fad_points import governing_kr
from .report_qualification import qualification_table
from .reports import report_document, table, text

RERUN_VERSION = '1.2.0'  # 1.2.0: Kr of the governing point over the whole crack front (0.99.41, R-52); 1.1.0: the comparison page prints the source and method qualification block (0.96.1, E-03)
IDENTITY_KEYS = {'input_hash', 'fingerprint', 'scope_fingerprint', 'study_hash', 'engine_version', 'created_at', 'fad_svg', 'svg', 'dataset_sha256',
                 'sha256', 'generated_at'}
REL_TOL, ABS_TOL = 1e-9, 1e-12


def flatten(value, path=()):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from flatten(v, path + (str(k),))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from flatten(v, path + (str(i),))
    else:
        yield path, value


def same(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if math.isnan(a) and math.isnan(b):
            return True
        return math.isclose(a, b, rel_tol=REL_TOL, abs_tol=ABS_TOL)
    return a == b


def compare(stored, current, limit=300):
    a, b = dict(flatten(stored)), dict(flatten(current))
    identity, changed, added, removed = [], [], [], []
    for path in sorted(set(a) | set(b), key=lambda p: [x.zfill(6) if x.isdigit() else x for x in p]):
        key = '/'.join(path)
        is_identity = any(p in IDENTITY_KEYS for p in path)
        if path not in b:
            (identity if is_identity else removed).append({'path': key, 'stored': a[path]})
        elif path not in a:
            (identity if is_identity else added).append({'path': key, 'current': b[path]})
        elif not same(a[path], b[path]):
            row = {'path': key, 'stored': a[path], 'current': b[path]}
            if isinstance(a[path], (int, float)) and isinstance(b[path], (int, float)) and not isinstance(a[path], bool):
                row['relative'] = (b[path] - a[path])/abs(a[path]) if a[path] else None
            (identity if is_identity else changed).append(row)
    numeric = [r for r in changed if r.get('relative') is not None]
    return {'changed': changed[:limit], 'added': added[:limit], 'removed': removed[:limit], 'identity': identity[:limit],
            'counts': {'changed': len(changed), 'added': len(added), 'removed': len(removed), 'identity': len(identity), 'leaves': len(set(a) | set(b))},
            'largest_relative_change': max((abs(r['relative']) for r in numeric), default=0.0),
            'identical': not (changed or added or removed)}


def assessment_key_rows(stored, current):
    def kmat(r):
        return next((t['value'] for t in r.get('trace', []) if t.get('symbol') == 'Kmat'), None)

    def kr(r):
        return governing_kr(r.get('fad'))                 # 0.99.41 (R-52): the whole crack front where it was evaluated
    rows = [('Solution', stored.get('method'), current.get('method')), ('Engine version', stored.get('engine_version'), current.get('engine_version')),
            ('Lr', stored.get('lr'), current.get('lr')), ('Kr (governing point)', kr(stored), kr(current)), ('Kmat', kmat(stored), kmat(current)),
            ('FAD status', (stored.get('fad') or {}).get('status'), (current.get('fad') or {}).get('status')),
            ('Lr cut-off', (stored.get('fad') or {}).get('lr_max_assessment'), (current.get('fad') or {}).get('lr_max_assessment')),
            ('Applicability', (stored.get('applicability') or {}).get('status'), (current.get('applicability') or {}).get('status')),
            ('Disposition', stored.get('disposition'), current.get('disposition'))]
    return [{'quantity': q, 'stored': s, 'current': c, 'same': same(s, c)} for q, s, c in rows]


def summary_rows(record_type, stored, current):
    if record_type == 'assessment':
        return assessment_key_rows(stored, current)
    keys = ('fad_status', 'status', 'method', 'lr', 'kr', 'disposition') if record_type == 'tool_run' else ('status', 'disposition', 'engine_version')
    src = (lambda r: r) if record_type == 'tool_run' else (lambda r: r.get('summary', r))
    rows = []
    for k in keys:
        s, c = src(stored).get(k), src(current).get(k)
        if s is not None or c is not None:
            rows.append({'quantity': k.replace('_', ' '), 'stored': s, 'current': c, 'same': same(s, c)})
    return rows


def _fmt(v):
    if isinstance(v, float):
        return f'{v:.9g}'
    return '—' if v is None else str(v)


def rerun_html(rec):
    head = [('Record', f'{rec["record_type"].replace("_", " ")} {rec["record_id"]} · {rec["name"]}'), ('Stored versions', rec['stored_versions']),
            ('Current versions', rec['current_versions']), ('Re-run at (UTC)', rec['rerun_at'])]
    if rec.get('refusal'):
        body = (f'<h1>Re-run · {text(rec["name"])}</h1><p class="notice"><strong>Not re-runnable on the current engine.</strong> {text(rec["refusal"])}</p>'
                + table(('Field', 'Value'), [(text(a), text(_fmt(b))) for a, b in head])
                + qualification_table('re-run comparison', RERUN_VERSION))
        return report_document(rec['name'] + ' · Re-run', body)
    d = rec['difference']
    verdict = ('No difference: every result leaf matches within a relative tolerance of 1e-9 (identity fields excepted).' if d['identical'] else
               f'{d["counts"]["changed"]} result values changed, {d["counts"]["added"]} added, {d["counts"]["removed"]} removed; '
               f'largest relative change {d["largest_relative_change"]:.3g}.')
    rows = [(text(r['quantity']), text(_fmt(r['stored'])), text(_fmt(r['current'])), 'same' if r['same'] else '<b class="warn">differs</b>') for r in rec['summary']]
    diff_rows = [(text(r['path']), text(_fmt(r.get('stored'))), text(_fmt(r.get('current'))),
                  text(f'{r["relative"]:+.3g}') if r.get('relative') is not None else '') for r in d['changed']]
    diff_rows += [(text(r['path']), '—', text(_fmt(r['current'])), 'added') for r in d['added']]
    diff_rows += [(text(r['path']), text(_fmt(r['stored'])), '—', 'removed') for r in d['removed']]
    body = (f'<div class="toolbar"><a href="/">Back to workspace</a></div><p class="eyebrow">FFS WORKBENCH / RECORD RE-RUN</p><h1>Re-run · {text(rec["name"])}</h1>'
            f'<p class="notice"><strong>{text(verdict)}</strong><br>The stored record is unchanged. This page compares it with a fresh calculation of the same '
            'request on the current engine; it is not a new record and carries no review.</p>'
            + table(('Field', 'Value'), [(text(a), text(_fmt(b))) for a, b in head])
            + '<h2>Key quantities</h2>' + table(('Quantity', 'Stored', 'Current', ''), rows)
            + '<h2>Differences</h2>' + (table(('Path', 'Stored', 'Current', 'Relative'), diff_rows) if diff_rows else '<p>None.</p>')
            + f'<p class="muted">{d["counts"]["identity"]} identity fields (fingerprints, hashes, engine version) differ as expected when the engine changes; '
              f'{d["counts"]["leaves"]} leaves compared. Listing limited to 300 rows per kind.</p>'
            + qualification_table('re-run comparison', RERUN_VERSION))
    return report_document(rec['name'] + ' · Re-run', body)
