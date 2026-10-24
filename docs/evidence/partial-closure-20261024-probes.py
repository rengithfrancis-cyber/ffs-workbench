"""Read-only research for Claude's partial-completion plan; not an engineering solver.

Run from the repository root with Python 3.9+: python3 -B this_file.py
Reads the frozen revision with git; imports no application and opens no database.
The M2 and G42 variants are hypotheses, NOT published corrections.
"""
import ast
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess

REVISION = '57f9b86ae419eb19a9697310229fad6ef144821c'
GIT = '/Applications/Xcode.app/Contents/Developer/usr/bin/git'
if not Path(GIT).exists():
    GIT = 'git'


def source(path):
    return subprocess.check_output([GIT, 'show', REVISION + ':' + path])


def functions_only(data, names):
    tree = ast.parse(data)
    selected = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert {n.name for n in selected} == set(names)
    namespace = {'math': math}
    exec(compile(ast.Module(body=selected, type_ignores=[]), '<frozen functions>', 'exec'), namespace)
    return namespace


WF_PATH = 'backend/ffs/weight_function.py'
wf_data = source(WF_PATH)
wf = functions_only(wf_data, ['crack_front_coefficients', 'g2_g4_at_phi'])


def exact_moment(m, q, degree):
    """Independent binomial integration of h1/h2 times (x/a)^degree, a=1.

    u=1-x/z below the split; v=x/z-1 above it. Integrate each power
    analytically, without the application's segment integrator or G2-G4 formulas.
    The result is normalized by sqrt(pi/Q), giving the influence coefficient.
    """
    z = m['z']
    vmax = 1 / z - 1
    lower = math.sqrt((1 + z) * z / math.pi) * z**degree * math.fsum(
        coefficient * math.fsum(
            math.comb(degree, j) * (-1)**j / (power + j + 1)
            for j in range(degree + 1))
        for coefficient, power in [(1, -.5), (m['m1'], .5), (m['m2'], 1.5)])
    upper = math.sqrt((1 - z) * z / math.pi) * z**degree * math.fsum(
        coefficient * math.fsum(
            math.comb(degree, j) * vmax**(power+j+1) / (power+j+1)
            for j in range(degree + 1))
        for coefficient, power in [(1, -.5), (m['m3'], 0), (m['m4'], .5)])
    return (lower + upper) / math.sqrt(math.pi / q)


def midpoint_moment(m, q, degree, n=20000):
    """Second, numerical route: square-root substitutions remove singularities."""
    z = m['z']
    vmax = 1/z - 1
    lower_scale = 2 * math.sqrt((1+z)*z/math.pi)
    upper_scale = 2 * math.sqrt((1-z)*z*vmax/math.pi)
    total = 0.0
    for i in range(n):
        w = (i+.5)/n
        u, v = w*w, vmax*w*w
        total += lower_scale*(1+m['m1']*u+m['m2']*u*u)*(z*(1-u))**degree
        total += upper_scale*(1+m['m3']*math.sqrt(v)+m['m4']*v)*(z*(1+v))**degree
    return total/n/math.sqrt(math.pi/q)


def case(g0, g1, q, angle):
    m = wf['crack_front_coefficients'](g0, g1, q, math.radians(angle))
    candidate = {**m, 'm2': -m['m2']}
    printed_g = wf['g2_g4_at_phi'](m, q)
    # Change 909*eta*z to 910*eta*z in 9B.288, retaining all other terms.
    candidate_g = printed_g[:]
    candidate_g[2] += math.sqrt(q)/(45045*math.pi)*m['m3']*m['eta']*m['z']
    p_mom = [exact_moment(m, q, k) for k in range(5)]
    c_mom = [exact_moment(candidate, q, k) for k in range(5)]
    return {
        'g0': g0, 'g1': g1, 'q': q, 'angle_degrees': angle,
        'printed_m': m,
        'printed_identity_ratios': [p_mom[0]/g0, p_mom[1]/g1],
        'candidate_m2_identity_ratios': [c_mom[0]/g0, c_mom[1]/g1],
        'g234_printed': printed_g,
        'g234_from_candidate_m2_integrals': c_mom[2:],
        'g234_with_candidate_910': candidate_g,
        'candidate_g_absolute_errors': [abs(a-b) for a,b in zip(candidate_g,c_mom[2:])],
    }


grid = [case(g0, g0*ratio, q, angle)
        for g0 in (.4, 1.0921, 2.0)
        for ratio in (.2, .5, .8)
        for q in (1.0, 1.5189, 3.0)
        for angle in (5, 10, 20, 30, 45, 60, 70, 80, 85)]
identity_error = max(abs(v-1) for c in grid for v in c['candidate_m2_identity_ratios'])
g_error = max(v for c in grid for v in c['candidate_g_absolute_errors'])
assert identity_error < 1e-9
assert g_error < 1e-9

# PTB-14 Example 9.7, PDF 393, final Table E9.7-1 rows (printed rounded values).
a0 = [1.04271, -.77580, 3.06489, -2.06776, -3.23915, 5.28242, -2.11657]
a1 = [.18679, .29401, 1.30264, -.95596, -.68886, .88928, -.28829]
g0 = sum(v*.5**i for i,v in enumerate(a0))
g1 = sum(v*.5**i for i,v in enumerate(a1))
ptb = case(g0, g1, 1+1.464*(4/7.5)**1.65, 45)
ptb['reference'] = 'PTB-14:2023 Example 9.7, PDF 392-396, printed 9-36 to 9-40'
ptb['published_rounded_g234'] = [.3094, .1993, .1339]
ptb['published_rounded_m1_m3'] = [-.3327, -.7720]
ptb['published_values_are_rounded_not_exact_or_an_erratum'] = True

quad_checks = []
for angle in (10, 45, 80):
    m = wf['crack_front_coefficients'](1.0921,.5202,1.5189,math.radians(angle))
    for variant in ('printed', 'candidate_m2'):
        mm = m if variant == 'printed' else {**m, 'm2': -m['m2']}
        errors = [abs(exact_moment(mm,1.5189,k)-midpoint_moment(mm,1.5189,k)) for k in range(5)]
        assert max(errors) < 1e-6
        quad_checks.append({'angle':angle,'variant':variant,'max_absolute_error':max(errors)})

sub_data = source('backend/ffs/toughness_9f.py')
sub = functions_only(sub_data, ['subsize_charpy'])['subsize_charpy'](30,0,.125,False)
inventory = json.loads(source('backend/ffs/data/coverage_2021.json'))
partial_entries = [e for e in inventory['entries'] if e['implementation_status']=='partial']
assert len(partial_entries) == 26
expected_ids = {'clause:9.4.3.1', 'clause:9B.14.4',
                'solution:KCSCLE1', 'solution:KCSCLE2', 'solution:RCSCLE1', 'solution:RCSCLE2'}
expected_ids.update('equation:9B.' + str(i) for i in range(281, 301))
assert {e['id'] for e in partial_entries} == expected_ids
explicit_limits = {}
for entry in inventory['entries']:
    note = entry.get('remaining', '')
    if entry['implementation_status'] != 'partial' and re.search(
            r'not implemented|not available|not reproduced|not performed|remains partial|stay partial|stays partial|diagnostic',
            note, re.I):
        explicit_limits.setdefault(note, []).append(entry['id'])
result = {
    'purpose':'Independent scoping research; no implementation change, source correction approval, or engineering qualification',
    'revision':REVISION,'inventory_version':inventory['version'],
    'source_hashes':{WF_PATH:hashlib.sha256(wf_data).hexdigest(),
                     'backend/ffs/toughness_9f.py':hashlib.sha256(sub_data).hexdigest()},
    'partial_entries':partial_entries,
    'other_explicit_limitations':[{'ids': ids, 'remaining': note} for note,ids in explicit_limits.items()],
    'candidate_changes':{
        '9B.291':'M2=(3-M1)/3 instead of (M1-3)/3; inferred from moment identities, not official errata',
        '9B.288':'910*eta*z instead of 909*eta*z; inferred from fourth moment, not official errata'},
    'coefficient_grid':{'cases':len(grid),'angles':[5,10,20,30,45,60,70,80,85],
                        'max_candidate_identity_error':identity_error,'max_candidate_G_absolute_error':g_error,
                        'scope':'Algebraic coefficient grid, not validation of every geometry, table cell, or endpoint limit'},
    'ptb_9_7':ptb,'quadrature_checks':quad_checks,
    'representative_rounded_ptb_inputs':case(1.0921,.5202,1.5189,45),
    'errata_9F3_9F4_probe':{'input':'US: CVss=30 ft-lb, tss=0.125 in, TTss=0 F',
                           'baseline':sub,'official_errata_temperature_shift':-sub['t_shift'],
                           'energy_conversion_unchanged_by_errata':sub['cv_std']},
    'limits':['No end-to-end assessment, browser, database or AWS action.',
              'No proof of 0/90 degree limiting behavior or suitability of arbitrary G0/G1 combinations.',
              'Candidates need independent derivation and a recorded source/engineering decision before FAD use.',
              'Official July 2023 errata does not list 9.4.3.1, 9B.288 or 9B.291.']}
print(json.dumps(result,indent=2,ensure_ascii=False))
