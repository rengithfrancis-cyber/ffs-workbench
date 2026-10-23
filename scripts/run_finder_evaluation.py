"""Run the assessment finder evaluation set (docs/finder_evaluation_set.json; 0.99.29, EDR-H68).

    python3 scripts/run_finder_evaluation.py --out report.json            # search, filters and questions only (no model)
    FFS_FINDER_MODEL=<id> AWS_REGION=<region> python3 scripts/run_finder_evaluation.py --model --out report.json

For every case: the first results for the raw words, and for the words with the intended facts confirmed (the acceptable entries in the
first three, the expected label, entries that must not appear, the questions asked). Failure scenarios are always simulated with a fake
model and must leave search unchanged. With --model, each description is also read by the configured Bedrock model (repeated cases
several times), and its proposals are compared with the intended facts: correct, contradicting, unexpected assumptions, readings the
case forbids, dropped proposals, latency and tokens. The workspace is a disposable SQLite file; descriptions are not stored.

The expectations are a draft for the PE evaluation partners to refine; this runner measures, it does not qualify anything."""
import argparse
import json
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.finder import FINDER_VERSION, catalog, search  # noqa: E402
from backend.finder_model import PROMPT_VERSION, Interpreter, settings  # noqa: E402
from backend.storage import Store  # noqa: E402

SET = ROOT/'docs/finder_evaluation_set.json'


class _Failure(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.response = {'Error': {'Code': code}}


class _ReadTimeoutError(Exception):
    pass


class _Scripted:
    """A fake model for the failure scenarios."""
    def __init__(self, scenario):
        self.scenario = scenario

    def converse(self, **_):
        if self.scenario == 'throttled':
            raise _Failure('ThrottlingException')
        if self.scenario == 'denied':
            raise _Failure('AccessDeniedException')
        if self.scenario == 'timeout':
            raise _ReadTimeoutError('read timed out')
        return {'output': {'message': {'content': [{'text': 'not a tool call'}]}}, 'usage': {'inputTokens': 10, 'outputTokens': 5}}


def _ids(result, n=3):
    return [r['id'] for r in result['results'][:n]]


def _search_checks(case):
    raw = search(case['prompt'], {}, 12)
    confirmed = search(case['prompt'], case['intended_facts'], 12)
    top3 = _ids(confirmed)
    out = {'raw_top3': _ids(raw), 'raw_suggestions': [f"{s['facet']}={s['value']}" for s in raw['suggestions']],
           'top3': top3, 'labels': {r['id']: r['label'] for r in confirmed['results'][:3]},
           'questions': [q['facet'] for q in confirmed['questions']]}
    if case['acceptable']:
        out['acceptable_in_top3'] = any(a in top3 for a in case['acceptable'])
    if case.get('expect_label'):
        first = next((r for r in confirmed['results'] if r['id'] in case['acceptable']), None)
        out['label_ok'] = bool(first) and first['label'] == case['expect_label']
    if case.get('must_not_top3'):
        out['forbidden_in_top3'] = [x for x in case['must_not_top3'] if x in top3]
    if case['essential_questions']:
        out['essential_unknown'] = all(k not in case['intended_facts'] for k in case['essential_questions'])
        out['essential_asked'] = [k for k in case['essential_questions'] if k in out['questions']]
        out['no_match_while_unknown'] = not any(r['label'] == 'match' and r['kind'] == 'route' and any(m['facet'] in case['essential_questions'] for m in r['missing'])
                                                for r in confirmed['results'])
    return out


def _model_checks(case, interpreter, repeat):
    runs = []
    for _ in range(repeat):
        r = interpreter.interpret(case['prompt'], {}, None)
        if not r['available']:
            runs.append({'available': False, 'reason': r['reason']})
            continue
        proposed = {p['facet']: p['value'] for p in r['proposals']}
        intended = case['intended_facts']
        runs.append({'available': True, 'proposed': proposed, 'conflicts': [c['facet'] for c in r['conflicts']],
                     'question': (r['question'] or {}).get('facet'), 'dropped': r['dropped'], **r['usage'],
                     'correct': sorted(k for k, v in proposed.items() if intended.get(k) == v),
                     'contradicting': sorted(k for k, v in proposed.items() if k in intended and intended[k] != v),
                     'unexpected': sorted(k for k in proposed if k not in intended),
                     'forbidden': sorted(k for k, v in (case.get('must_not_propose') or {}).items() if proposed.get(k) == v)})
    readings = {json.dumps(x.get('proposed'), sort_keys=True) for x in runs if x['available']}
    return {'runs': runs, 'consistent': len(readings) <= 1}


def _scenario_check(case, store):
    interpreter = Interpreter(store, client=_Scripted(case['scenario']))
    import os
    from unittest import mock
    env = {'FFS_FINDER_MODEL': 'scenario.fake'}
    if case['scenario'] == 'budget':
        env['FFS_FINDER_MONTHLY_TOKENS'] = '0'
    before = _ids(search(case['prompt'], case['intended_facts'], 12), 12)
    with mock.patch.dict(os.environ, env):
        r = interpreter.interpret(case['prompt'], {}, None)
    after = _ids(search(case['prompt'], case['intended_facts'], 12), 12)
    return {'reason': r.get('reason'), 'fell_back': (not r['available']) and r.get('reason') == case['scenario'] and before == after and bool(after)}


def evaluate(path=SET, interpreter=None, store=None):
    data = json.loads(Path(path).read_text())
    ids = {e['id'] for e in catalog()['entries']}
    cases = []
    with tempfile.TemporaryDirectory() as tmp:
        store = store or Store(Path(tmp)/'evaluation.sqlite')
        for case in data['cases']:
            unknown = [a for a in case['acceptable'] + case.get('must_not_top3', []) if a not in ids]
            if unknown:
                raise SystemExit(f"{case['id']}: unknown catalog entries {unknown}")
            row = {'id': case['id'], 'category': case['category'], **_search_checks(case)}
            if case.get('scenario'):
                row['scenario'] = _scenario_check(case, store)
            elif interpreter is not None:
                row['model'] = _model_checks(case, interpreter, case.get('repeat', 1))
            cases.append(row)
    return {'set_version': data['version'], 'finder_version': FINDER_VERSION, 'prompt_version': PROMPT_VERSION,
            'model': settings()['model'] if interpreter is not None else None, 'at': datetime.now(timezone.utc).isoformat(),
            'summary': summarise(cases), 'cases': cases}


def summarise(cases):
    def rate(rows, key):
        rows = [r for r in rows if key in r]
        hits = [r['id'] for r in rows if r[key] is True]
        return {'passed': len(hits), 'of': len(rows), 'misses': [r['id'] for r in rows if r[key] is not True]}
    by = lambda c: [r for r in cases if r['category'] == c]
    critical = [r['id'] for r in cases if r.get('forbidden_in_top3') or r.get('label_ok') is False
                or (r.get('scenario') and not r['scenario']['fell_back'])]
    s = {'clear_acceptable_in_top3': rate(by('clear'), 'acceptable_in_top3'),
         'incomplete_essential_asked': {'passed': sum(1 for r in by('incomplete') if r.get('essential_asked')), 'of': len(by('incomplete')),
                                        'misses': [r['id'] for r in by('incomplete') if not r.get('essential_asked')]},
         'unsupported_acceptable_in_top3': rate(by('unsupported'), 'acceptable_in_top3'),
         'unsupported_label': rate(by('unsupported'), 'label_ok'),
         'failure_fallback': {'passed': sum(1 for r in by('failure') if r['scenario']['fell_back']), 'of': len(by('failure')),
                              'misses': [r['id'] for r in by('failure') if not r['scenario']['fell_back']]},
         'critical_failures': critical}
    model = [(r['id'], run) for r in cases for run in r.get('model', {}).get('runs', [])]
    if model:
        ok = [run for _, run in model if run['available']]
        s['model'] = {'runs': len(model), 'answered': len(ok), 'refusals': dict(Counter(run['reason'] for _, run in model if not run['available'])),
                      'correct': sum(len(run['correct']) for run in ok), 'contradicting': sum(len(run['contradicting']) for run in ok),
                      'unexpected_assumptions': sum(len(run['unexpected']) for run in ok),
                      'forbidden_readings': sorted({i for i, run in model if run.get('forbidden')}),
                      'inconsistent_cases': [r['id'] for r in cases if r.get('model') and not r['model']['consistent']],
                      'dropped': sum(run['dropped'] for run in ok),
                      'input_tokens': sum(run['input_tokens'] for run in ok), 'output_tokens': sum(run['output_tokens'] for run in ok),
                      'latency_ms_max': max((run['latency_ms'] for run in ok), default=None)}
    return s


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--out', required=True)
    parser.add_argument('--model', action='store_true', help='also read each description with the model named by FFS_FINDER_MODEL')
    args = parser.parse_args(argv)
    interpreter = None
    with tempfile.TemporaryDirectory() as tmp:
        store = Store(Path(tmp)/'evaluation.sqlite')
        if args.model:
            if not settings()['model']:
                parser.error('--model needs FFS_FINDER_MODEL (and AWS credentials for Bedrock)')
            interpreter = Interpreter(store)
        report = evaluate(interpreter=interpreter, store=store)
    Path(args.out).write_text(json.dumps(report, indent=1) + '\n')
    print(json.dumps(report['summary'], indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
