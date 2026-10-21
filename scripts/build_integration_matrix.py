"""Write docs/COVERAGE_INTEGRATION_MATRIX.md — one row per named stress-intensity solution: how the product reaches it (0.99.3, EDR-H42).

Codex's coverage audit of 0.99.2 found that the calculation library is broader than the assessment workflow: some solutions stop at
standalone tools, some options are missing from the assessment forms and the starter cases cover part of the methods. This matrix is
the record of that integration state. For every K solution of the inventory it lists the paired reference-stress solution, the
inventory status, the calculator tool that runs it, whether the solution guide offers it as an assessment route (over every
declaration the guide accepts), the guided samples that exercise it, the tests the coverage map names, and the gap class.
Regenerate after every increment:  python3 scripts/build_integration_matrix.py   (a test fails when the page is stale).
"""
import itertools
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TOOL_OF = {'KP': 'plate', 'KPH': 'hole', 'KPE': 'embedded', 'KCE': 'embedded', 'KSE': 'embedded', 'KCT': 'through_wall', 'KCSCL': 'longitudinal / infinite',
           'KCSCC': 'circumferential', 'KS': 'sphere', 'KN': 'nozzle', 'KRC': 'ring', 'KB': 'bar', 'KFW': 'fillet'}
WEIGHT_FUNCTION = {'KPSCL2', 'KPSCE3', 'KCSCLL3', 'KCSCLE3', 'KCSCCL3', 'KCSCCE3', 'KSSCCL3', 'KSSCCE3'}
GAP_CLASSES = {
    'route_and_sample': 'assessment route and guided sample',
    'route_no_sample': 'assessment route, no guided sample (starter case to add)',
    'tool_only': 'standalone tool only (assessment/template workflow to add or scope to state)',
}


def tool_of(code):
    if code in WEIGHT_FUNCTION:
        return 'weight_function'
    for prefix in sorted(TOOL_OF, key=len, reverse=True):
        if code.startswith(prefix):
            return TOOL_OF[prefix]
    return ''


def declarations():
    """Every declaration the guide distinguishes: the guide reads component, crack, orientation, extent, surface and loading for every
    component, the attachment for a fillet tee joint and the shell and nozzle position for a nozzle; the joint only selects the residual
    clause. Enumerating those (about 1,300 declarations) covers every candidate the guide can offer."""
    import typing
    from backend.ffs.models import SolutionDeclaration
    fields = SolutionDeclaration.model_fields

    def values(name):
        out = []
        for a in typing.get_args(fields[name].annotation):
            if isinstance(a, str):
                out.append(a)
            elif typing.get_args(a):
                out += [v for v in typing.get_args(a) if isinstance(v, str)]
        return out
    base = ['component', 'crack', 'orientation', 'extent', 'surface', 'loading']
    for combo in itertools.product(*[values(k) for k in base]):
        d = dict(zip(base, combo))
        extras = [{}]
        if d['component'] == 'fillet_tee_joint':
            extras = [{'attachment': a} for a in values('attachment')]
        elif d['component'] == 'nozzle':
            extras = [{'shell': sh, 'nozzle_position': pos} for sh in values('shell') for pos in values('nozzle_position')]
        for extra in extras:
            full = {**d, **extra}
            try:
                SolutionDeclaration.model_validate(full)
            except Exception:   # noqa: BLE001
                continue
            yield full


def guide_reach():
    """Per solution code: the set of guide statuses under which it is listed, over every declaration."""
    from backend.ffs.solution_guide import guide
    reach = defaultdict(set)
    routes = defaultdict(set)
    for d in declarations():
        try:
            g = guide(d)
        except Exception:   # noqa: BLE001
            continue
        for c in g['candidates']:
            for s in c.get('solutions') or []:
                reach[s['code']].add(c['status'])
                if c['status'] == 'available':
                    routes[s['code']].add(c['id'])
    return reach, routes


def sample_codes():
    """Guided samples per solution code, by calculating each sample's request (the engine names the solution pair)."""
    from backend.ffs.engine import calculate
    from backend.ffs.journey import samples
    from backend.ffs.models import CalculationRequest
    out = defaultdict(list)
    for s in samples():
        try:
            result = calculate(CalculationRequest.model_validate(s['request']))
            code = result.get('method') or ''
        except Exception:   # noqa: BLE001
            code = ''
        if code:
            out[code].append(s['code'])
    return out


def build():
    inventory = json.loads((ROOT/'backend/ffs/data/coverage_2021.json').read_text())
    solutions = {r['source_id']: r for r in inventory['entries'] if r['kind'] == 'solution'}
    clauses = {r['source_id']: r for r in inventory['entries'] if r['kind'] == 'clause'}
    reach, routes = guide_reach()
    samples_by = sample_codes()
    rows, classes = [], Counter()
    for code, r in sorted(solutions.items()):
        if not code.startswith('K') or code == 'KNCC':
            continue
        pair = r.get('paired_solution') or ''
        statuses = reach.get(code, set())
        offered = 'available' in statuses
        tool = tool_of(code)
        samples_ = sorted(set(samples_by.get(code, [])))
        if offered and samples_:
            gap = 'route_and_sample'
        elif offered:
            gap = 'route_no_sample'
        else:
            gap = 'tool_only'
        classes[gap] += 1
        parent = clauses.get(r.get('parent_clause') or '', {})
        tests = sorted({t for t in (r.get('validation_evidence') or []) + (parent.get('validation_evidence') or []) if str(t).startswith('tests/')})
        rows.append({'code': code, 'pair': pair, 'status': r['implementation_status'], 'tool': tool, 'offered': offered, 'routes': sorted(routes.get(code, [])),
                     'guide_statuses': sorted(statuses), 'samples': samples_, 'tests': tests, 'gap': gap, 'remaining': r.get('remaining', '')})
    lines = ['# Coverage integration matrix', '',
             f"Inventory **{inventory['version']}** (application {inventory['application_version']}); generated by `scripts/build_integration_matrix.py`. "
             'One row per named stress-intensity solution (its paired reference-stress solution beside it): the calculator tool that runs it, whether the '
             'solution guide offers it as an assessment route for any declaration, the guided samples that exercise it (by calculating each sample), the '
             'tests the coverage map names, and the integration gap class. Implementation status is the inventory\'s; nothing here claims qualification.', '',
             '## Summary', '', '| Gap class | Solutions |', '|---|---:|']
    for key, title in GAP_CLASSES.items():
        lines.append(f'| {title} | {classes.get(key, 0)} |')
    lines += [f'| total named K solutions | {len(rows)} |', '',
              f"Assessment routes offered: **{sum(1 for r in rows if r['offered'])}**; standalone tool only: **{classes.get('tool_only', 0)}**; "
              f"with a guided sample: **{classes.get('route_and_sample', 0)}**; guided samples in the library: **{len({s for r in rows for s in r['samples']})}**.", '',
              '## Matrix', '', '| K solution | R solution | Inventory | Tool | Assessment route(s) | Guided samples | Tests | Gap |', '|---|---|---|---|---|---|---|---|']
    for r in rows:
        lines.append(f"| {r['code']} | {r['pair']} | {r['status']} | {r['tool']} | {', '.join(r['routes']) if r['offered'] else '— (' + ', '.join(r['guide_statuses'] or ['not listed']) + ')'} | "
                     f"{', '.join(r['samples']) or '—'} | {len(r['tests'])} | {GAP_CLASSES[r['gap']]} |")
    lines += ['', '## Remaining text per solution (inventory)', '', '| K solution | Remaining |', '|---|---|']
    for r in rows:
        lines.append(f"| {r['code']} | {r['remaining'].replace('|', '/')} |")
    lines += ['', '## Reading the gap classes', '',
              '- **assessment route and guided sample**: the solution is reachable from the start dialog and a starter case exercises it; the PEs review the case.',
              '- **assessment route, no guided sample**: reachable, but no starter case shows it; a representative case is to be added and reviewed.',
              '- **standalone tool only**: the solution runs as a calculator with immutable tool-run records but not as a saved assessment or template; '
              'the coverage integration plan either adds the workflow or states the tool-only scope.', '']
    return '\n'.join(lines) + '\n', rows, classes


def main(out=None):
    text, rows, classes = build()
    path = Path(out) if out else ROOT/'docs/COVERAGE_INTEGRATION_MATRIX.md'
    path.write_text(text)
    print(path, len(rows), 'solutions', dict(classes))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
