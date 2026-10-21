"""Infinite-length longitudinal surface crack in a cylinder (KCSCLL1/RCSCLL1 and KCSCLL2/RCSCLL2).

Source: supplied 2021 PDF 547–548 (9B.5.4, Eqs. 9B.176/177; 9B.5.5, Eq. 9B.178; Table 9B.10, PDF 595–596),
PDF 787 (9C.5.4, Eqs. 9C.64–9C.66; 9C.5.5), PDF 775 (9C.2.2.3, Eqs. 9C.4/9C.5) and PDF 799–805 (9C.14,
Eq. 9C.124, Table 9C.1). A stateless calculator: deepest-point K from internal pressure (KCSCLL1) or from a
fourth-order polynomial primary stress with crack-face pressure (KCSCLL2), an optional residual stress
(uniform or polynomial, Eq. 9B.178 without crack-face pressure), the paired reference stress and a FAD point.
"""
from copy import deepcopy
from functools import lru_cache
from itertools import product
import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace

from .fad import fad_ordinate, step_8_9
from .interaction_table import InteractionUnavailable, lookup_xi
from .pressure import FULL_PRESSURE

CALCULATOR_VERSION = '1.2.0'   # 1.2.0 (0.98.7): the printed notes and limits recorded with every result
DATASETS = {'9B.10': ('table_9b_10_2021.json', '2154003702e39475063b50b4eb155cf58d27200a7cedb40edb428981ff418e22'),
            '9C.1': ('table_9c_1_2021.json', '98d3285a3378691cc341761d22aed554e05a19418724c10bd0e953433c392972')}


@lru_cache(maxsize=2)
def _dataset(table):
    filename, expected = DATASETS[table]
    raw = Path(__file__).with_name('data').joinpath(filename).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f'Table {table} dataset integrity check failed.')
    data = json.loads(raw)
    return data, {tuple(n['ratios']): n for n in data['nodes']}


def _bracket(name, axis, value):
    for node in axis:
        if math.isclose(value, node, rel_tol=1e-12, abs_tol=1e-14):
            return [(node, 1.0)]
    if not axis[0] <= value <= axis[-1]:
        raise ValueError(f'{name} = {value:.6g} is outside the table ({axis[0]:g} to {axis[-1]:g}); extrapolation is not supported.')
    high = next(i for i, node in enumerate(axis) if node > value)
    w = (value-axis[high-1])/(axis[high]-axis[high-1])
    return [(axis[high-1], 1-w), (axis[high], w)]


def lookup(table, field, t_over_ri, a_over_t):
    data, nodes = _dataset(table)
    brackets = [_bracket('t/Ri', data['axes'][0], t_over_ri), _bracket('a/t', data['axes'][1], a_over_t)]
    value, corners = None, []
    for (t, wt), (a, wa) in product(*brackets):
        node = nodes[(t, a)]
        v = node[field]
        term = [wt*wa*x for x in v] if isinstance(v, list) else wt*wa*v
        value = term if value is None else ([p+q for p, q in zip(value, term)] if isinstance(v, list) else value+term)
        corners.append({'ratios': [t, a], 'weight': wt*wa, 'value': v, 'pdf_page': node['pdf_page']})
    return value, {'table': table, 'dataset_sha256': DATASETS[table][1], 'source': deepcopy(data['source']),
                   'interpolation': data['interpolation'], 'corners': corners, 'notes': data.get('source_notes', [])}


def solve(spec):
    """Deepest-point K, residual K and paired reference stress in the spec's own (consistent) units.

    Shared by the stateless calculator and the assessment engine. K values are in stress·√length.
    """
    ri, t, a, p = spec.inside_radius, spec.thickness, spec.depth, spec.pressure
    ro = ri + t
    if not 0 < a < t:
        raise ValueError('The crack depth must satisfy 0 < a < t.')
    a_over_t, t_over_ri = a/t, t/ri
    if a_over_t > 0.8:
        raise ValueError('KCSCLL1 is limited to a/t ≤ 0.8 (9B.5.4.2(c)).')
    polynomial = spec.loading == 'polynomial'
    if polynomial:
        if spec.stress is None:
            raise ValueError('KCSCLL2 needs the primary stress coefficients σ0–σ4.')
        if spec.pressure:
            raise ValueError('In polynomial mode enter the hoop stress profile and the crack-face pressure; leave internal pressure at 0.')
    elif spec.stress is not None or spec.crack_face_pressure:
        raise ValueError('Stress coefficients and crack-face pressure apply to the polynomial (KCSCLL2) mode only.')
    if spec.residual_profile is not None and spec.residual_stress:
        raise ValueError('Enter either a uniform residual stress or a residual stress profile, not both.')
    residual = list(spec.residual_profile) if spec.residual_profile is not None else [spec.residual_stress, 0, 0, 0, 0]
    column = 'inside' if spec.surface == 'inside' else 'outside'
    g, g_lookup = lookup('9B.10', column, t_over_ri, a_over_t)
    root = math.sqrt(math.pi*a)
    if polynomial:
        # Eq. 9B.178: crack-face pressure adds to σ0.
        stress = list(spec.stress)
        bracket = g[0]*(stress[0]+spec.crack_face_pressure) + sum(g[i]*stress[i]*a_over_t**i for i in range(1, 5))
        kp = bracket*root
        k_equation = '9B.178'
    elif spec.surface == 'inside':
        r = a/ri  # Eq. 9B.176: crack-face pressure is included in the bracket
        bracket = 2*g[0] - 2*g[1]*r + 3*g[2]*r**2 - 4*g[3]*r**3 + 5*g[4]*r**4
        kp = p*ro**2/(ro**2-ri**2)*bracket*root
        k_equation = '9B.176'
    else:
        r = a/ro  # Eq. 9B.177
        bracket = 2*g[0] + 2*g[1]*r + 3*g[2]*r**2 + 4*g[3]*r**3 + 5*g[4]*r**4
        kp = p*ri**2/(ro**2-ri**2)*bracket*root
        k_equation = '9B.177'
    k_residual = sum(g[i]*residual[i]*a_over_t**i for i in range(5))*root  # Eq. 9B.178, no crack-face pressure
    # Reference stress.
    if polynomial:
        pm = sum(v/(i+1) for i, v in enumerate(stress))                         # Eq. 9C.4
        pb = -stress[1]/2 - stress[2]/2 - 9*stress[3]/20 - 6*stress[4]/15         # Eq. 9C.5
        if pm <= 0:
            raise ValueError('A compressive or zero primary membrane stress is outside this reference-stress branch.')
        alpha, ms = a_over_t, 1/(1-a_over_t)
        ref = (pb + math.sqrt(pb**2 + 9*(ms*pm*(1-alpha)**2)**2))/(3*(1-alpha)**2)  # Eq. 9C.64
        reference = {'branch': 'shell_9c64_polynomial', 'equations': ['9C.4', '9C.5', '9C.64', '9C.65', '9C.66'],
                     'pm': pm, 'pb': pb, 'alpha': alpha, 'ms': ms, 'sigma_ref': ref,
                     'note': 'RCSCLL2 uses the 9C.5.4 reference stress with Pm/Pb from the primary polynomial (9C.2.2.3) at every t/Ri; '
                             'the 9C.14 heavy-wall tables give F_ref·p for pressure only and are not used for a general profile '
                             '(the same policy as the semi-elliptical polynomial modes).'
                             +(' t/Ri ≥ 1: heavy-wall applicability of the shell formula is not established.' if t_over_ri >= 1 else '')}
    elif t_over_ri < 1:
        pm = p*ri/t                                            # Eq. 9C.48
        pb = p/2 if spec.surface == 'inside' else -p/2         # Eq. 9C.49 / 9C.50
        alpha = a_over_t                                       # Eq. 9C.66
        ms = 1/(1-alpha)                                       # Eq. 9C.65
        ref = (pb + math.sqrt(pb**2 + 9*(ms*pm*(1-alpha)**2)**2))/(3*(1-alpha)**2)  # Eq. 9C.64
        reference = {'branch': 'shell_9c64', 'equations': ['9C.48', '9C.49' if spec.surface == 'inside' else '9C.50', '9C.64', '9C.65', '9C.66'],
                     'pm': pm, 'pb': pb, 'alpha': alpha, 'ms': ms, 'sigma_ref': ref}
    else:
        f_ref, f_lookup = lookup('9C.1', 'internal' if spec.surface == 'inside' else 'external', t_over_ri, a_over_t)
        ref = f_ref*p                                          # Eq. 9C.124
        reference = {'branch': 'heavy_wall_9c124', 'equations': ['9C.124', 'Table 9C.1'], 'f_ref': f_ref, 'sigma_ref': ref,
                     'lookup': f_lookup, 'note': 'Table 9C.1 prints its second column as "a/c"; for an infinite-length crack it is read as a/t, '
                                                 'matching the a/t grid of Table 9C.2.'}
    if not all(math.isfinite(v) for v in (kp, k_residual, ref)):
        raise ValueError('Inputs exceed the supported numerical range.')
    return {'polynomial': polynomial, 'residual': residual, 't_over_ri': t_over_ri, 'a_over_t': a_over_t, 'g': g, 'g_lookup': g_lookup,
            'k_equation': k_equation, 'bracket': bracket, 'kp': kp, 'k_residual': k_residual, 'reference': reference, 'sigma_ref': ref}


def _limit(clause, condition, value, satisfied, note=''):
    return {'clause': clause, 'condition': condition, 'value': value, 'satisfied': bool(satisfied), 'note': note}


def solution_limits(spec, polynomial, t_over_ri, a_over_t, reference):
    """The printed notes of 9B.5.4–9B.5.6 and 9C.5.4–9C.5.6 evaluated for the entered inputs (0.98.7)."""
    return [_limit('9B.5.4.2(c)(1)', '0 ≤ a/t ≤ 0.8', a_over_t, 0 <= a_over_t <= 0.8 + 1e-12),
            _limit('9B.5.4.2(c)(2)', '0.001 ≤ t/Ri ≤ 3.0', t_over_ri, 0.001 - 1e-12 <= t_over_ri <= 3.0 + 1e-12, 'Table 9B.10 range without extrapolation'),
            _limit('9B.5.4.2(b)', 'G0–G4 from Table 9B.10 (bilinear interpolation, project choice EDR-B14)', None, True),
            _limit('9B.5.5.2(b)', 'polynomial coefficients per 9B.2.2.3 (x from the cracked surface)', spec.loading, True,
                   'supplied by the engineer, not fitted here' if polynomial else 'not used (pressure form Eqs. 9B.176/9B.177)'),
            _limit('9C.5.4.2 / 9C.5.5.2', 'Pm, Pb: pressure Eqs. 9C.48–9C.50 (Pb = +p/2 inside, −p/2 outside) or Eqs. 9C.4/9C.5 for the polynomial; heavy-wall Table 9C.1 for 1 ≤ t/Ri ≤ 3 under pressure',
                   reference['branch'], True, 'shell/heavy-wall split at t/Ri = 1 (EDR-C27)' if not polynomial else 'shell formula at every t/Ri (pressure-only heavy-wall tables)')]


def infinite_crack(spec):
    si = spec.unit_system == 'SI'
    a = spec.depth
    solved = solve(spec)
    polynomial, residual, t_over_ri, a_over_t = solved['polynomial'], solved['residual'], solved['t_over_ri'], solved['a_over_t']
    g, g_lookup, k_equation, bracket = solved['g'], solved['g_lookup'], solved['k_equation'], solved['bracket']
    kp, k_residual, reference, ref = solved['kp'], solved['k_residual'], solved['reference'], solved['sigma_ref']
    lr = ref/spec.yield_strength
    # FAD point at the deepest point with plasticity interaction (as in the main engine).
    divisor = 6 if spec.constraint == 'plane_strain' else 2
    kp_raw, kres_raw = kp, k_residual
    kp, k_residual, step89 = step_8_9(kp, k_residual)                # 0.99.23 (EDR-H62): 9.4.3.2 STEPs 8/9
    a_eff = a + (k_residual/spec.yield_strength)**2/(divisor*math.pi)
    phi0 = math.sqrt(a_eff/a)
    kj = phi0*k_residual
    xi, xi_source, missing = 1.0, 'No residual stress: interaction contribution is zero.', None
    x = None
    if k_residual > 0:
        if kp <= 0:
            xi_source = 'K-primary = 0: Φ = Φ0 (9.4.3.2(j)(3)).'
        else:
            x = kj*lr/kp
            try:
                xi = lookup_xi(lr, x)['xi']; xi_source = 'Table 9.3 (automatic, bilinear interpolation pending review)'
            except InteractionUnavailable as exc:
                xi, missing = None, str(exc)
    phi = phi0*xi if xi is not None else None
    kf = 1/math.sqrt(1000) if si else 1.0  # MPa√mm → MPa√m; US inputs give psi√in directly
    kr = (kp + phi*k_residual)*kf/spec.toughness if phi is not None else None
    limit = fad_ordinate(lr) if lr <= spec.lr_max else None
    if lr > spec.lr_max or (kr is not None and limit is not None and kr > limit):
        status = 'outside_envelope'
    elif kr is None:
        status = 'incomplete'
    else:
        status = 'within_envelope'
    k_unit = 'MPa√m' if si else 'psi√in'
    if not all(math.isfinite(v) for v in (kp, k_residual, ref, lr)):
        raise ValueError('Inputs exceed the supported numerical range.')
    return {'calculator_version': CALCULATOR_VERSION, 'solution': 'KCSCLL2 / RCSCLL2' if polynomial else 'KCSCLL1 / RCSCLL1',
            'limits': solution_limits(spec, polynomial, t_over_ri, a_over_t, reference),
            'loading': spec.loading, 'surface': spec.surface, 'residual_profile': residual,
            't_over_ri': t_over_ri, 'a_over_t': a_over_t, 'g': g, 'g_lookup': g_lookup, 'k_equation': k_equation,
            'bracket': bracket, 'kp': kp_raw*kf, 'k_residual': kres_raw*kf, **({'step_8_9': step89} if step89 else {}), 'k_unit': k_unit, 'reference_stress': reference,
            'stress_unit': 'MPa' if si else 'psi', 'lr': lr, 'lr_max': spec.lr_max,
            'fad': {'phi0': phi0, 'kj': kj*kf, 'x': x, 'xi': xi, 'xi_source': xi_source, 'missing': missing, 'phi': phi, 'kr': kr,
                    'kr_limit': limit, 'status': status, 'constraint': spec.constraint},
            'disposition': 'not_evaluated',
            'notes': ['Deepest point only (an infinite-length crack has no surface tip).',
                      ('Primary stress is the supplied fourth-order polynomial (x from the cracked surface) plus crack-face pressure; the fit to a general distribution is a user step (9B.2.2.3).'
                       if polynomial else 'Pressure is the primary load.')+' Residual stress (uniform or polynomial) enters with the Table 9.3 interaction.',
                      ('Reference stress: Eq. 9C.64 with Pm/Pb from Eqs. 9C.4/9C.5 (9C.5.5).' if polynomial else
                       'Reference stress: 9C.64 shell branch for t/Ri < 1; heavy-wall Eq. 9C.124 with Table 9C.1 for 1 ≤ t/Ri ≤ 3 (same split as the semi-elliptical full-pressure mode).'),
                      'Applicability, load classification, toughness basis and engineering review are not established by this calculator.'],
            'source_pdf_pages': [547, 548, 595, 596, 775, 787] if polynomial else [547, 548, 595, 596, 787, 799, 805]}


# Assessment-engine adapters (CalculationRequest → solver spec in US units).
def validate_infinite_selection(request, example):
    if request.crack_length != 'infinite':
        return
    if example['surface'] != 'inside' and not example.get('generic'):      # the outside families (0.99.5) take Eq. 9B.177 / Table 9B.10 outside
        raise ValueError('Infinite-length mode is available for inside-surface templates only; the outside report templates '
                         'keep their original geometry and unverified stress coordinates.')
    if request.coefficients.mode == 'manual':
        raise ValueError('Manual A0/A1 rows belong to the semi-elliptical solution. Infinite-length mode uses Table 9B.10 G0–G4; '
                         'select the published example or automatic coefficient source.')
    if request.pressure_sif == FULL_PRESSURE:
        raise ValueError('Eq. 9B.187 is the semi-elliptical pressure solution. Infinite-length mode uses Eq. 9B.176 (KCSCLL1); '
                         'select the example pressure method.')
    if request.pressure_reference == 'neglect_small_bending':
        raise ValueError('Infinite-length mode uses Pb = p/2 (9C.49; -p/2 outside, 9C.50) in Eq. 9C.64; select automatic or include pressure bending.')


def infinite_spec(example, values):
    pressure_template = example['method'] == 'KCSCLE1'
    outside = example['surface'] == 'outside'
    return SimpleNamespace(
        unit_system='US', surface=example['surface'], inside_radius=values['inside_radius'], thickness=values['thickness'],
        depth=values['depth'], loading='pressure' if pressure_template else 'polynomial',
        pressure=values['pressure'] if pressure_template else 0.0,
        stress=None if pressure_template else list(values['primary_stress']),
        crack_face_pressure=0.0 if (pressure_template or outside) else values['pressure'],     # no crack-face pressure on an outside crack
        residual_stress=0.0, residual_profile=list(values.get('residual_profile', [0.0]*5)))
