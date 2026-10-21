"""Circumferential surface cracks in a cylinder: semi-elliptical (KCSCCE1, KCSCCE2 / RCSCCE1, RCSCCE2) and 360° (KCSCCL1,
KCSCCL2 / RCSCCL1, RCSCCL2).

Sources (supplied 2021 PDF, equations read on the rendered pages):
- 9B.5.7–9B.5.8 Eqs. 9B.179–9B.186 with Table 9B.11 (PDF 548–549, 597–598).
- 9B.5.13–9B.5.14 Eqs. 9B.194–9B.202 with Tables 9B.14 (inside) and 9B.15 (outside) (PDF 551–553, 633–716); G2–G4 from the
  9B.14.3 weight-function relations (Eqs. 9B.267–9B.280), Q from Eqs. 9B.15/9B.16.
- 9C.5.7–9C.5.8 Eqs. 9C.67–9C.84 (PDF 788–789) and 9C.5.13–9C.5.14 Eqs. 9C.87–9C.106 (PDF 790–792).

A stateless calculator in the request's consistent units (US: in, psi, lbf, lbf·in; SI: mm, MPa, N, N·mm). K is reported
in psi√in or MPa√m. Interpretations are recorded in register EDR-C24 to EDR-C28.
"""
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path

from .fad import fad_ordinate
from .interaction_table import InteractionUnavailable, lookup_xi

CALCULATOR_VERSION = '1.1.0'   # 1.1.0 (0.98.8): heavy-wall Tables 9C.3/9C.4, the 9B.5.14.2(e) long-crack blend, the printed limits
DATASETS = {'9B.11': ('table_9b_11_2021.json', 'a6df58436fb42d6a9ce4f39e02dd9fa0cd9a69a6d4c29664bf779bafc642b511'),
            '9B.14': ('table_9b_14_2021.json', '179c5f46f6d172efee74173411daac996be61d3ad66dd0a9a9ba0a25eea1e6ec'),
            '9B.15': ('table_9b_15_2021.json', 'c251b2071c1673bad6b2b5a7c80943e2bab284f2138676a396b6f7ca2a34025b')}


@lru_cache(maxsize=3)
def _dataset(table):
    filename, expected = DATASETS[table]
    raw = Path(__file__).with_name('data').joinpath(filename).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f'Table {table} dataset integrity check failed.')
    data = json.loads(raw)
    data['index'] = {tuple(n['ratios']): n for n in data['nodes']}
    return data


def _bracket(axis, value, name, table):
    if not axis[0] - 1e-12 <= value <= axis[-1] + 1e-12:
        raise ValueError(f'{name} = {value:.6g} is outside Table {table} ({axis[0]:g} to {axis[-1]:g}); extrapolation is not supported.')
    for lo, hi in zip(axis, axis[1:]):
        if lo - 1e-12 <= value <= hi + 1e-12:
            if math.isclose(value, lo, rel_tol=1e-12, abs_tol=1e-14):
                return [(lo, 1.0)]
            if math.isclose(value, hi, rel_tol=1e-12, abs_tol=1e-14):
                return [(hi, 1.0)]
            w = (value - lo)/(hi - lo)
            return [(lo, 1 - w), (hi, w)]
    return [(axis[-1], 1.0)]


def table_9b_11(surface, t_over_ri, a_over_t):
    data = _dataset('9B.11')
    corners = [(t, wt, a, wa) for t, wt in _bracket(data['axes'][0], t_over_ri, 't/Ri', '9B.11')
               for a, wa in _bracket(data['axes'][1], a_over_t, 'a/t', '9B.11')]
    g = [0.0]*5
    used = []
    for t, wt, a, wa in corners:
        node = data['index'][(t, a)]
        g = [x + wt*wa*v for x, v in zip(g, node[surface])]
        used.append({'t_over_ri': t, 'a_over_t': a, 'weight': wt*wa, 'g': node[surface], 'pdf_page': node['pdf_page']})
    return g, {'table': '9B.11', 'surface': surface, 'corners': used, 'dataset_sha256': DATASETS['9B.11'][1], 'interpolation': data['interpolation']}


def table_9b_14_15(surface, t_over_ri, a_over_c, a_over_t):
    table = '9B.14' if surface == 'inside' else '9B.15'
    data = _dataset(table)
    axes = data['axes']
    long_crack = a_over_c < axes[1][0] - 1e-12
    requested_a_over_c = a_over_c
    if long_crack:
        # 9B.5.14.2(e): for a/c < 0.03125 interpolate between the table at a/c = 0.03125 and the long-flaw values G^L·(2φ/π)^6
        # (Eqs. 9B.191/9B.192 with G^L from Table 9B.11), linearly in a/c from a/c = 0 (EDR-C116). With β = 2φ/π the long-flaw
        # term is G^L·β^6, so the blend is a coefficient row; G5/G6 have no long-flaw values and keep the table row.
        a_over_c = axes[1][0]
    corners, coefficient = [], {k: [0.0]*7 for k in ('a0', 'a1', 'a5', 'a6')}
    for t, wt in _bracket(axes[0], t_over_ri, 't/Ri', table):
        for c, wc in _bracket(axes[1], a_over_c, 'a/c', table):
            for a, wa in _bracket(axes[2], a_over_t, 'a/t', table):
                node = data['index'][(t, c, a)]
                w = wt*wc*wa
                if not node['available']:
                    raise ValueError(f'Table {table} gives no coefficients at t/Ri = {t:.4g}, a/c = {c:g}, a/t = {a:g} (printed ">360°": the crack '
                                     'would be longer than the circumference). This geometry cannot be interpolated.')
                for k in coefficient:
                    coefficient[k] = [x + w*v for x, v in zip(coefficient[k], node[k])]
                corners.append({'ratios': [t, c, a], 'weight': w, 'pdf_page': node['pdf_page']})
    evidence = {'table': table, 'surface': surface, 'corners': corners, 'dataset_sha256': DATASETS[table][1],
                'interpolation': data['interpolation'], 'label_discrepancies': data['label_discrepancies']}
    if long_crack:
        g_long, long_lookup = table_9b_11(surface, t_over_ri, a_over_t)
        w = requested_a_over_c/axes[1][0]
        for k, gl in (('a0', g_long[0]), ('a1', g_long[1])):
            coefficient[k] = [w*v for v in coefficient[k]]
            coefficient[k][6] += (1 - w)*gl
        evidence.update(long_crack={'a_over_c': requested_a_over_c, 'weight_table': w, 'g0_long': g_long[0], 'g1_long': g_long[1],
                                    'table_9b_11': long_lookup, 'equations': ['9B.191', '9B.192'],
                                    'note': 'a/c < 0.03125: G0 and G1 blended linearly in a/c between the long-flaw values G^L·(2φ/π)^6 (Table 9B.11) '
                                            'at a/c = 0 and the Table values at a/c = 0.03125 (9B.5.14.2(e), EDR-C116); G5 and G6 keep the 0.03125 row.'})
    return coefficient, evidence


def q_factor(a, c):
    return 1 + 1.464*(a/c)**1.65 if a <= c else 1 + 1.464*(c/a)**1.65   # Eqs. 9B.15 / 9B.16


def g2_g4(g0, g1, q, deepest):
    """9B.14.3 weight-function relations (Eqs. 9B.267–9B.280): deepest point (φ = π/2) and surface point (φ = 0)."""
    if deepest:
        m1 = 2*math.pi/math.sqrt(2*q)*(3*g1 - g0) - 24/5
        m2, m3 = 3.0, 6*math.pi/math.sqrt(2*q)*(g0 - 2*g1) + 8/5
        s = math.sqrt(2*q)/math.pi
        return [s*(16/15 + m1/3 + 16*m2/105 + m3/12), s*(32/35 + m1/4 + 32*m2/315 + m3/20), s*(256/315 + m1/5 + 256*m2/3465 + m3/30)]
    n1 = 3*math.pi/math.sqrt(q)*(2*g0 - 5*g1) - 8
    n2 = 15*math.pi/math.sqrt(q)*(3*g1 - g0) + 15
    n3 = 3*math.pi/math.sqrt(q)*(3*g0 - 10*g1) - 8
    s = math.sqrt(q)/math.pi
    return [s*(4/5 + 2*n1/3 + 4*n2/7 + n3/2), s*(4/7 + n1/2 + 4*n2/9 + 2*n3/5), s*(4/9 + 2*n1/5 + 4*n2/11 + n3/3)]


def poly(a_coefficients, beta):
    return sum(v*beta**j for j, v in enumerate(a_coefficients))


def membrane_bending(s):
    """Eqs. 9C.4/9C.5 (≡ 9B.4/9B.5) for σ(x) = Σ σi (x/t)^i."""
    return s[0] + s[1]/2 + s[2]/3 + s[3]/4 + s[4]/5, -s[1]/2 - s[2]/2 - 9*s[3]/20 - 6*s[4]/15


def u_semi(a_over_t, ri_over_t):
    """Eqs. 9C.99/9C.100; Ri/t > 20 uses 20; 1 < Ri/t < 2 interpolates between Ri/t = 1 and 2."""
    if ri_over_t < 1 - 1e-12:
        raise ValueError('Ri/t < 1: Eqs. 9C.99/9C.100 are given for Ri/t ≥ 1; the heavy-wall reference stress of 9C.14 (Table 9C.4) applies to pressure loading.')
    u2 = lambda r: 1.3068 - 0.495*a_over_t + (0.055*a_over_t - 0.026)*r
    u1 = 1.601 - 0.550*a_over_t
    r = min(ri_over_t, 20.0)
    if r >= 2:
        return u2(r)
    return u1 + (u2(2.0) - u1)*(r - 1)


def u_360(a_over_t, ri_over_t):
    """Eqs. 9C.69 / 9C.84 for 2 ≤ Ri/t ≤ 20; Ri/t > 20 uses 20."""
    return 1.3807 - 0.2978*a_over_t + (0.003*a_over_t - 0.0154)*min(ri_over_t, 20.0)


def rcscce1(spec, sigma_ml, sigma_mc, pb, c):
    """Eqs. 9C.87–9C.98 for the reference stress of a semi-elliptical circumferential crack."""
    ri, t = spec.inside_radius, spec.thickness
    ro = ri + t
    a = spec.depth
    x, tau = a/t, t/ro
    alpha = (a/t)/(1 + t/c)                                                      # 9C.93
    theta = math.pi*c/(4*(ri if spec.surface == 'inside' else ro))              # 9C.97 / 9C.98
    A = x*((1 - tau)*(2 - 2*tau + x*tau) + (1 - tau + x*tau)**2)/(2*(1 + (2 - tau)*(1 - tau)))   # 9C.94
    arg = A*math.sin(theta)
    if not -1 <= arg <= 1:
        raise ValueError('The reference-stress parameter A·sin θ is outside [−1, 1] (Eq. 9C.92); the crack is outside this solution.')
    psi = math.acos(arg)                                                          # 9C.92
    z_inv = 2*psi/math.pi - (x*theta/math.pi)*(2 - 2*tau + x*tau)/(2 - tau)       # 9C.91
    if z_inv <= 0:
        raise ValueError('The net-section factor Z is not positive (Eq. 9C.91): the remaining ligament has no capacity in this solution.')
    z = 1/z_inv
    pm_eq = math.sqrt(((sigma_mc - sigma_ml)**2 + sigma_mc**2 + sigma_ml**2)/2)   # 9C.90
    u = u_semi(a/t, ri/t)
    ref = (pb + math.sqrt(pb**2 + 9*(u*z*pm_eq*(1 - alpha)**2)**2))/(3*(1 - alpha)**2)   # 9C.87
    return {'branch': 'RCSCCE1', 'sigma_ml': sigma_ml, 'sigma_mc': sigma_mc, 'pm_eq': pm_eq, 'pb': pb, 'alpha': alpha, 'theta': theta,
            'tau': tau, 'A': A, 'psi': psi, 'z': z, 'u': u, 'sigma_ref': ref, 'equations': ['9C.87', '9C.88', '9C.89', '9C.90', '9C.91', '9C.92',
            '9C.93', '9C.94', '9C.95', '9C.96', '9C.97' if spec.surface == 'inside' else '9C.98', '9C.99/9C.100']}


def rcscce2_moment(spec, base, c, moment):
    """Eqs. 9C.101–9C.106: the net-section moment term added to the 9C.5.13 reference stress."""
    ri, t = spec.inside_radius, spec.thickness
    rm, x = ri + t/2, spec.depth/t
    theta = math.pi*c/(4*(ri if spec.surface == 'inside' else spec.inside_radius + t))
    beta = math.pi/2*(1 - (theta/math.pi)*x - base['pm_eq']/spec.yield_strength)            # 9C.102
    if theta + beta <= math.pi:
        denominator = 2*rm**2*t*(2*math.sin(beta) - x*math.sin(theta))                     # 9C.101
        equation = '9C.101'
    else:
        beta = math.pi*(1 - x - base['pm_eq']/spec.yield_strength)/(2 - x)               # 9C.106
        denominator = 2*rm**2*t*(2 - x)*math.sin(beta)                                    # 9C.105
        equation = '9C.105'
    if beta <= 0 or denominator <= 0:
        raise ValueError('The net-section moment capacity is not positive (Eqs. 9C.101–9C.106): collapse of the cracked section.')
    term = moment/denominator
    return {**base, 'branch': 'RCSCCE2', 'moment': moment, 'beta': beta, 'moment_term': term, 'moment_equation': equation,
            'sigma_ref_9c513': base['sigma_ref'], 'sigma_ref': base['sigma_ref'] + term,
            'equations': base['equations'] + [equation, '9C.102' if equation == '9C.101' else '9C.106', '9C.103' if spec.surface == 'inside' else '9C.104']}


def heavy_wall_reference(spec, table, c=None):
    """9C.14 for a circumferential crack under pressure only: σref = F_ref·p from Table 9C.3 (360°) or 9C.4 (semi-elliptical), 1 ≤ t/Ri ≤ 3 (0.98.8)."""
    from .heavy_wall import lookup_f_ref_circumferential
    ri, t, a, p = spec.inside_radius, spec.thickness, spec.depth, spec.pressure
    if spec.loading != 'pressure' or spec.axial_force or spec.moment or getattr(spec, 'moment_x', 0) or getattr(spec, 'moment_y', 0):
        raise ValueError('The heavy-wall reference stress of 9C.14 (Tables 9C.3/9C.4) is given for internal pressure only (σref = F_ref·p); '
                         'with an axial force, a moment or a polynomial stress the thick-wall circumferential crack is outside the solutions implemented here.')
    if p <= 0:
        raise ValueError('The heavy-wall reference stress of 9C.14 needs a positive internal pressure.')
    ratios = {'t_over_ri': t/ri, 'a_over_t': a/t} if table == '9C.3' else {'t_over_ri': t/ri, 'a_over_c': a/c, 'a_over_t': a/t}
    f_ref, lookup = lookup_f_ref_circumferential(table, ratios, spec.surface)
    return {'branch': f'heavy_wall_9c124 (Table {table})', 'f_ref': f_ref, 'sigma_ref': f_ref*p, 'equations': ['9C.124', f'Table {table}'], 'lookup': lookup,
            'note': 'σref = F_ref·p (Eq. 9C.124); F_ref includes the crack-face pressure for an inside crack and none for an outside crack (9C.14.1).'}


def _rcsccl1_reference(ri, t, a, p, axial_force, moment, inside):
    """RCSCCL1 (Eqs. 9C.67–9C.76) for a 360° circumferential crack in a cylinder of inside radius ri, thickness t, depth a, under pressure p,
    axial force and moment; U by Eq. 9C.69 with Ri/t clamped to [2, 20] (9C.5.7.1 bullets)."""
    ro = ri + t
    area = math.pi*(ro**2 - ri**2)
    sigma_ml = p*ri**2/(ro**2 - ri**2) + axial_force/area                                                          # 9C.74
    sigma_mc = p*ri/t                                                                                               # 9C.75
    pbg = moment*ro/(0.25*math.pi*(ro**4 - ri**4))                                                                  # 9C.76
    if inside:
        sig_ml = sigma_ml*(ro**2 - ri**2)/(ro**2 - (ri + a)**2)                                                     # 9C.70
        mr = pbg*3*math.pi/16*(ro**4 - ri**4)/(ro**4 - ri*(ri + a)**3)                                              # 9C.71
    else:
        sig_ml = sigma_ml*(ro**2 - ri**2)/((ro - a)**2 - ri**2)                                                     # 9C.72
        mr = pbg*3*math.pi/16*(ro**4 - ri**4)/(ro*(ro - a)**3 - ri**4)                                              # 9C.73
    u = u_360(a/t, min(max(ri/t, 2.0), 20.0))                                                                       # 9C.69 (2 ≤ Ri/t ≤ 20)
    nr = u*math.sqrt(((sigma_mc - sig_ml)**2 + sigma_mc**2 + sig_ml**2)/2)                                          # 9C.68
    ref = mr/2 + math.sqrt(nr**2 + mr**2/4)                                                                         # 9C.67
    return {'branch': 'RCSCCL1', 'ri': ri, 'ri_over_t': ri/t, 'sigma_ml': sigma_ml, 'sigma_mc': sigma_mc, 'pbg': pbg, 'Sigma_ml': sig_ml, 'mr': mr, 'nr': nr,
            'u': u, 'sigma_ref': ref, 'equations': ['9C.67', '9C.68', '9C.69', '9C.70/9C.71' if inside else '9C.72/9C.73', '9C.74', '9C.75', '9C.76']}


def _heavy_at_ri_t_1(spec, table, c=None):
    """The 9C.14 value at Ri/t = 1 for the entered a/t (and a/c): the table row t/Ri = 1 (9C.5.7.1 bullet, EDR-C117)."""
    from .heavy_wall import lookup_f_ref_circumferential
    a, t = spec.depth, spec.thickness
    ratios = {'t_over_ri': 1.0, 'a_over_t': a/t} if table == '9C.3' else {'t_over_ri': 1.0, 'a_over_c': a/c, 'a_over_t': a/t}
    f_ref, lookup = lookup_f_ref_circumferential(table, ratios, spec.surface)
    return {'f_ref': f_ref, 'sigma_ref': f_ref*spec.pressure, 'lookup': lookup}


def _limit(clause, condition, value, satisfied, note=''):
    return {'clause': clause, 'condition': condition, 'value': value, 'satisfied': bool(satisfied), 'note': note}


def solution_limits(spec, polynomial, reference, lookup):
    """The printed notes of 9B.5.7.2/9B.5.14.2 and 9C.5.7.2/9C.5.8/9C.5.13.2/9C.5.14.2 evaluated for the entered inputs (0.98.8)."""
    ri, t, a = spec.inside_radius, spec.thickness, spec.depth
    at, tr, rt = a/t, t/ri, ri/t
    out = []
    if spec.shape == '360':
        out += [_limit('9B.5.7.2(c)(1)', '0 ≤ a/t ≤ 0.8', at, 0 <= at <= 0.8 + 1e-12),
                _limit('9B.5.7.2(c)(2)', '0.001 ≤ t/Ri ≤ 3.0', tr, 0.001 - 1e-12 <= tr <= 3.0 + 1e-12, 'Table 9B.11 range without extrapolation'),
                _limit('9B.5.7.2(d)', 'K is the maximum on the section at the location of maximum bending stress', None, True, 'stated; the moment term gives that location'),
                _limit('9B.5.8.2(b)', 'polynomial coefficients per 9B.2.2.3', spec.loading, True, 'supplied by the engineer' if polynomial else 'not used (pressure form Eq. 9B.179)'),
                _limit('9C.5.7.2 / 9C.5.8 bullets', 'U at Ri/t = 20 beyond; Ri/t = 1 by 9C.5.13 with 2c = 2πR; 1 < Ri/t < 2 interpolated; Ri/t < 1 by 9C.14 (pressure only)', rt, True,
                       reference['branch'])]
    else:
        c = spec.half_length
        out += [_limit('9B.5.14.2(d)(1)', '0 ≤ a/t ≤ 0.8', at, 0 <= at <= 0.8 + 1e-12),
                _limit('9B.5.14.2(d)(2)', '0.03125 ≤ a/c ≤ 2.0 (below 0.03125: the long-crack interpolation of note (e))', a/c, a/c <= 2.0 + 1e-12,
                       'long-crack blend applied (EDR-C116)' if lookup.get('long_crack') else ''),
                _limit('9B.5.14.2(d)(3)/(4)', 'G0–G4: φ ≤ π/2 with K(φ) = K(π − φ); G5, G6: 0 ≤ φ ≤ π', 'deepest π/2, tips 0 and π', True, 'tips by symmetry (EDR-C28)'),
                _limit('9B.5.14.2(d)(5)', '0 ≤ t/Ri ≤ 3.0', tr, 0 <= tr <= 3.0 + 1e-12),
                _limit('9B.5.14.2(g)/(h)', 'σ5, σ6 from the net-section moments (Eqs. 9B.201/9B.202); omit G5/G6 terms when the polynomial already includes them',
                       (getattr(spec, 'moment_x', 0.0), getattr(spec, 'moment_y', 0.0)), True, 'moments entered' if (getattr(spec, 'moment_x', 0) or getattr(spec, 'moment_y', 0)) else 'no net-section moment'),
                _limit('9C.5.13.2(b) / 9C.5.14.2(b)-(c)', 'Pm, Pb per 9C.2.2.3; pressure and axial force by the equivalent membrane stress; zero moment uses 9C.5.13',
                       reference['branch'], True, reference.get('note', '')),
                _limit('9C.5.13.2(c) / 9C.5.14.2(d)', 'heavy-wall 9C.14 (Table 9C.4) for Ri/t < 1 under pressure', rt, True, 'applied' if 'heavy_wall' in reference['branch'] else 'not needed')]
    return out


def circumferential(spec):
    si = spec.unit_system == 'SI'
    kf = 1/math.sqrt(1000) if si else 1.0
    ri, t, a, p = spec.inside_radius, spec.thickness, spec.depth, spec.pressure
    ro = ri + t
    inside = spec.surface == 'inside'
    t_over_ri, ri_over_t = t/ri, ri/t
    if not 0 < a/t <= 0.8 + 1e-12:
        raise ValueError('Circumferential surface-crack solutions require 0 < a/t ≤ 0.8 (9B.5.7.2(c), 9B.5.14.2(d)).')
    polynomial = spec.loading == 'polynomial'
    residual = list(spec.residual_profile or [0.0]*5)
    notes = []
    if spec.shape == '360':
        if not 0.001 <= t_over_ri <= 3.0:
            raise ValueError('Table 9B.11 covers 0.001 ≤ t/Ri ≤ 3.0.')
        g, lookup = table_9b_11(spec.surface, t_over_ri, a/t)
        root = math.sqrt(math.pi*a)
        area = math.pi*(ro**2 - ri**2)
        if polynomial:
            s = list(spec.stress)
            pc = spec.crack_face_pressure if inside else 0.0
            kp = (g[0]*(s[0] + pc) + sum(g[i]*s[i]*(a/t)**i for i in range(1, 5)))*root               # 9B.186
            k_equation, sigma = '9B.186', {'sigma': s, 'crack_face_pressure': pc}
            pm, pb = membrane_bending(s)
            sigma_mc = p*ri/t if p else 0.0                                                             # 9C.82 / 9C.83
            alpha, tau = a/t, t/ro
            zz = 1/(1 - alpha*((2 - 2*tau + alpha*tau)/(2 - tau)))                                       # 9C.79
            sig_m = math.sqrt(((sigma_mc - zz*pm)**2 + sigma_mc**2 + (zz*pm)**2)/2)                     # 9C.78

            def at2():
                u = u_360(a/t, max(ri_over_t, 2.0))
                return (pb + math.sqrt(pb**2 + 9*(u*sig_m*(1 - alpha)**2)**2))/(3*(1 - alpha)**2), u   # 9C.77
            if ri_over_t >= 2 - 1e-12:
                ref, u = at2()
                reference = {'branch': 'RCSCCL2', 'pm': pm, 'pb': pb, 'sigma_mc': sigma_mc, 'z': zz, 'sigma_m_eq': sig_m, 'u': u, 'alpha': alpha,
                             'tau': tau, 'sigma_ref': ref, 'equations': ['9C.77', '9C.78', '9C.79', '9C.80', '9C.81', '9C.82/9C.83', '9C.84']}
            elif ri_over_t >= 1 - 1e-12:
                # Ri/t = 1: 9C.5.13 with 2c = 2πR (inside Ri, outside Ro); 1 < Ri/t < 2: interpolate between σref(1) and σref(2) (EDR-C27).
                c_full = math.pi*(ri if inside else ro)
                at1 = rcscce1(spec, pm, sigma_mc, pb, c_full)
                ref2, u = at2()
                w = ri_over_t - 1
                ref = at1['sigma_ref']*(1 - w) + ref2*w
                reference = {'branch': 'RCSCCL2 (1 ≤ Ri/t < 2)', 'pm': pm, 'pb': pb, 'sigma_mc': sigma_mc, 'sigma_ref_ri_t_1': at1['sigma_ref'],
                             'sigma_ref_ri_t_2': ref2, 'weight': w, 'sigma_ref': ref, 'equations': ['9C.77', '9C.87 (2c = 2πR)', 'linear interpolation in Ri/t']}
                notes.append('1 ≤ Ri/t < 2: σref interpolated between 9C.5.13 at Ri/t = 1 (2c = 2πR) and 9C.77 at Ri/t = 2 (9C.5.8 note; register EDR-C27).')
            else:
                raise ValueError('Ri/t < 1 with a polynomial stress: the heavy-wall reference stress of 9C.14 (Table 9C.3) is given for internal pressure only; '
                                 'use the pressure form (KCSCCL1) for a thick-wall cylinder under pressure.')
        else:
            sigma_m = p*ri**2/(ro**2 - ri**2) + spec.axial_force/area + 2*spec.moment*(ro + ri)/(math.pi*(ro**4 - ri**4))   # 9B.184
            sigma_b = 2*spec.moment*(ro - ri)/(math.pi*(ro**4 - ri**4))                                                       # 9B.185
            s0, s1 = (sigma_m - sigma_b, 2*sigma_b) if inside else (sigma_m + sigma_b, -2*sigma_b)                          # 9B.180–9B.183
            pc = p if inside else 0.0
            kp = (g[0]*(s0 + pc) + g[1]*s1*(a/t))*root                                                                        # 9B.179
            k_equation, sigma = '9B.179', {'sigma_m': sigma_m, 'sigma_b': sigma_b, 'sigma_0': s0, 'sigma_1': s1, 'crack_face_pressure': pc}
            reference = _rcsccl1_reference(ri, t, a, p, spec.axial_force, spec.moment, inside)
            u = reference['u']
            if ri_over_t < 1 + 1e-12:
                # 9C.5.7.2(c): heavy-wall cylinder, Table 9C.3 (pressure only).
                reference = heavy_wall_reference(spec, '9C.3')
                notes.append('Ri/t ≤ 1: the 9C.14 heavy-wall reference stress σref = F_ref·p with Table 9C.3 (9C.5.7.2(c)); pressure only.')
            elif ri_over_t < 2 - 1e-12:
                # 9C.5.7.1 bullet: for 1 < Ri/t < 2 and pressure only, interpolate between σref of 9C.14 (at Ri/t = 1) and σref at Ri/t = 2 (EDR-C117).
                if spec.axial_force or spec.moment:
                    raise ValueError('1 < Ri/t < 2: the 9C.5.7 interpolation with the heavy-wall reference stress is given for pressure loading only; '
                                     'an axial force or moment is outside the solutions implemented here.')
                # 0.99.2 (Codex R-09, EDR-C130): the upper endpoint is the complete σref at Ri/t = 2 — the 9C.67–9C.75 chain evaluated for a
                # cylinder with Ri = 2t at the entered t, a and p — not the entered geometry with U clamped.
                heavy = _heavy_at_ri_t_1(spec, '9C.3')
                at2 = _rcsccl1_reference(2.0*t, t, a, p, 0.0, 0.0, inside)
                w = ri_over_t - 1
                ref = heavy['sigma_ref']*(1 - w) + at2['sigma_ref']*w
                reference = {'branch': 'RCSCCL1 (1 < Ri/t < 2)', 'sigma_ref_ri_t_1': heavy['sigma_ref'], 'f_ref_ri_t_1': heavy['f_ref'],
                             'sigma_ref_ri_t_2': at2['sigma_ref'], 'endpoint_ri_t_2': at2, 'sigma_ref_entered_geometry_u_at_2': reference['sigma_ref'],
                             'weight': w, 'sigma_ref': ref, 'u_at_2': at2['u'],
                             'equations': ['9C.124 (Table 9C.3 at t/Ri = 1)', '9C.67–9C.75 at Ri/t = 2 (Ri = 2t, entered t, a and p)', 'linear interpolation in Ri/t'],
                             'note': '9C.5.7.1: pressure only; σref at Ri/t = 1 from Table 9C.3 (t/Ri = 1 at the entered a/t) and σref at Ri/t = 2 from Eqs. 9C.67–9C.75 '
                                     'evaluated for Ri = 2t at the entered t, a and p (EDR-C130, superseding the EDR-C117 endpoint).'}
                notes.append('1 < Ri/t < 2: σref interpolated between the 9C.14 value at Ri/t = 1 (Table 9C.3) and the complete 9C.67 value at Ri/t = 2 (9C.5.7.1, EDR-C130).')
        k_residual = sum(g[i]*residual[i]*(a/t)**i for i in range(5))*root
        points = [{'position': 'deepest', 'beta': None, 'g': {f'G{i}': g[i] for i in range(5)}, 'kp': kp, 'k_residual': k_residual, 'fad_length': a}]
        solution = 'KCSCCL2 / RCSCCL2' if polynomial else 'KCSCCL1 / RCSCCL1'
        coefficients = {'table_9b_11': lookup}
        q = None
    else:
        c = spec.half_length
        if a/c > 2.0 + 1e-12:
            raise ValueError('Tables 9B.14/9B.15 cover 0.03125 ≤ a/c ≤ 2.0 (9B.5.14.2(d)); below 0.03125 the long-crack interpolation of note (e) applies.')
        if not 0 <= t_over_ri <= 3.0:
            raise ValueError('Tables 9B.14/9B.15 cover 0 ≤ t/Ri ≤ 3.0.')
        rows, lookup = table_9b_14_15(spec.surface, t_over_ri, a/c, a/t)
        q = q_factor(a, c)
        root = math.sqrt(math.pi*a/q)
        area = math.pi*(ro**2 - ri**2)
        sigma5 = spec.moment_x*ro/(0.25*math.pi*(ro**4 - ri**4))                                                                # 9B.201
        sigma6 = spec.moment_y*ro/(0.25*math.pi*(ro**4 - ri**4))                                                                # 9B.202
        points = []
        for position, beta in (('deepest', 1.0), ('tip_0', 0.0), ('tip_pi', 2.0)):
            sym_beta = min(beta, 2.0 - beta)                       # G0–G4: K(φ) = K(π − φ) (9B.5.14.2(d)(3))
            g0, g1 = poly(rows['a0'], sym_beta), poly(rows['a1'], sym_beta)
            g2, g3, g4 = g2_g4(g0, g1, q, deepest=(position == 'deepest'))
            # G5/G6: the printed polynomials diverge beyond φ = π/2 (G5 at φ = π is about −20 against ≈ 1 at φ = 0), so the far tip uses the
            # symmetry of net-section bending: G5(π − φ) = G5(φ), G6(π − φ) = −G6(φ) (G6 vanishes at the crack centre) (EDR-C28).
            g5 = poly(rows['a5'], sym_beta)
            g6 = poly(rows['a6'], sym_beta)*(-1 if beta > 1 else 1)
            gs = [g0, g1, g2, g3, g4]
            if polynomial:
                s = list(spec.stress)
                pc = spec.crack_face_pressure if inside else 0.0
                kp = (g0*(s[0] + pc) + sum(gs[i]*s[i]*(a/t)**i for i in range(1, 5)) + g5*sigma5 + g6*sigma6)*root            # 9B.196
            else:
                kp = g0*((p*ro**2 if inside else p*ri**2)/(ro**2 - ri**2) + spec.axial_force/area)*root                         # 9B.194 / 9B.195
            k_residual = sum(gs[i]*residual[i]*(a/t)**i for i in range(5))*root
            points.append({'position': position, 'beta': beta, 'g': {'G0': g0, 'G1': g1, 'G2': g2, 'G3': g3, 'G4': g4, 'G5': g5, 'G6': g6},
                           'kp': kp, 'k_residual': k_residual, 'fad_length': a if position == 'deepest' else c})
        k_equation = '9B.196' if polynomial else ('9B.194' if inside else '9B.195')
        if polynomial:
            s = list(spec.stress)
            pm, pb = membrane_bending(s)
            sigma = {'sigma': s, 'crack_face_pressure': spec.crack_face_pressure if inside else 0.0, 'sigma_5': sigma5, 'sigma_6': sigma6}
            # 9C.88 σml = pRi²/(Ro² − Ri²) + F/(π(Ro² − Ri²)) + Pm. A polynomial axial stress normally already contains the end-cap and
            # net-section axial stresses (EDR-C25): they are added only when the user states the polynomial excludes them.
            sigma_ml = pm + (0.0 if spec.polynomial_includes_axial else p*ri**2/(ro**2 - ri**2))
            base = rcscce1(spec, sigma_ml, p*ri/t, pb, c)
            moment = math.hypot(spec.moment_x, spec.moment_y)   # resultant net-section moment for 9C.5.14 (EDR-C26)
            reference = rcscce2_moment(spec, base, c, moment) if moment > 0 else {**base, 'branch': 'RCSCCE1 (9C.5.14 with M = 0, note c)'}
            reference.update(pm=pm)
        else:
            sigma = {'pressure_term': (p*ro**2 if inside else p*ri**2)/(ro**2 - ri**2), 'axial_term': spec.axial_force/area}
            if spec.moment_x or spec.moment_y:
                raise ValueError('The pressure solution KCSCCE1 has no net-section moment; use the polynomial form (KCSCCE2) with σ5/σ6.')
            if ri_over_t < 1 - 1e-12:
                reference = heavy_wall_reference(spec, '9C.4', c)                      # 9C.5.13.2(c): heavy-wall cylinder, Table 9C.4 (pressure only)
                notes.append('Ri/t < 1: the 9C.14 heavy-wall reference stress σref = F_ref·p with Table 9C.4 (9C.5.13.2(c)); pressure only.')
            else:
                reference = rcscce1(spec, p*ri**2/(ro**2 - ri**2) + spec.axial_force/area, p*ri/t, 0.0, c)   # Pb = 0 for pressure and axial force (EDR-C24)
        if lookup.get('long_crack') and (spec.moment_x or spec.moment_y):
            raise ValueError('a/c < 0.03125: the long-crack interpolation of 9B.5.14.2(e) gives no G5/G6 values; enter no net-section moment for a very long crack.')
        solution = ('KCSCCE2 / ' + reference['branch'].split(' ')[0]) if polynomial else 'KCSCCE1 / RCSCCE1'
        coefficients = {'table_9b_14_15': lookup}
    if any(pt['kp'] < 0 or pt['k_residual'] < 0 for pt in points):
        raise ValueError('Negative primary or residual stress intensity at a crack-front point is outside the tensile interaction branch implemented here.')
    ref = reference['sigma_ref']
    if not (math.isfinite(ref) and ref > 0):
        raise ValueError('The reference stress is not positive and finite for these inputs.')
    lr = ref/spec.yield_strength
    limit = fad_ordinate(lr) if lr <= spec.lr_max else None
    for pt in points:
        constraint = spec.deepest_constraint if pt['position'] == 'deepest' else spec.tip_constraint
        divisor = 6 if constraint == 'plane_strain' else 2
        pt['constraint'] = constraint
        kp, ksr, length = pt['kp'], pt['k_residual'], pt['fad_length']
        eff = length + (ksr/spec.yield_strength)**2/(divisor*math.pi)
        phi0 = math.sqrt(eff/length)
        xi, source, missing, x = 1.0, 'No residual stress: interaction contribution is zero.', None, None
        if ksr > 0:
            if kp == 0:
                source = 'K-primary = 0: Φ = Φ0 (9.4.3.2(j)(3)).'
            else:
                x = phi0*ksr*lr/kp
                try:
                    xi, source = lookup_xi(lr, x)['xi'], 'Table 9.3 (automatic, bilinear interpolation pending review)'
                except InteractionUnavailable as exc:
                    xi, missing = None, str(exc)
        phi = phi0*xi if xi is not None else None
        kr = (kp + phi*ksr)*kf/spec.toughness if phi is not None else None
        pt.update(kp=kp*kf, k_residual=ksr*kf, fad={'effective_length': eff, 'phi0': phi0, 'x': x, 'xi': xi, 'xi_source': source,
                                                      'missing': missing, 'phi': phi, 'kr': kr, 'kr_limit': limit,
                                                      'within_envelope': None if kr is None or limit is None else kr <= limit})
    krs = [pt['fad']['kr'] for pt in points]
    if lr > spec.lr_max or any(k is not None and limit is not None and k > limit for k in krs):
        status = 'outside_envelope'
    elif any(k is None for k in krs):
        status = 'incomplete'
    else:
        status = 'within_envelope'
    governing = max(points, key=lambda pt: pt['fad']['kr'] or 0)['position'] if status != 'incomplete' else None
    notes += ['Crack-face pressure is included for an inside crack; an outside crack has none.',
              'G0–G4 at the crack tips use φ = 0 (K(φ) = K(π − φ)). Both tips are evaluated: G5 is symmetric and G6 antisymmetric about the crack '
              'centre (the printed G5/G6 polynomials are not usable beyond φ = π/2); the larger driving force governs (register EDR-C28).' if spec.shape != '360' else
              '360° crack: K at the deepest point at the location of maximum bending stress (9B.5.7.2(d)).',
              'Residual stress enters through G0–G4 only (no crack-face pressure, no net-section bending).',
              'Applicability, load classification, toughness basis and engineering review are not established by this calculator.']
    return {'calculator_version': CALCULATOR_VERSION, 'solution': solution, 'limits': solution_limits(spec, polynomial, reference, lookup), 'shape': spec.shape, 'surface': spec.surface, 'loading': spec.loading,
            'k_equation': k_equation, 'q': q, 't_over_ri': t_over_ri, 'a_over_t': a/t, 'a_over_c': (a/spec.half_length if spec.shape != '360' else None),
            'points': points, 'k_unit': 'MPa√m' if si else 'psi√in', 'stress_unit': 'MPa' if si else 'psi', 'length_unit': 'mm' if si else 'in',
            'stresses': sigma, 'reference_stress': reference, 'lr': lr, 'lr_max': spec.lr_max, 'fad_status': status, 'governing_point': governing,
            'constraints': {'deepest': spec.deepest_constraint, 'tips': spec.tip_constraint}, 'coefficients': coefficients, 'disposition': 'not_evaluated', 'notes': notes,
            'source_pdf_pages': [548, 549, 551, 552, 553, 597, 598, 788, 789, 790, 791, 792] + ([633, 716] if spec.shape != '360' else [])}
