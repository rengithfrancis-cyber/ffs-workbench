"""Cracks in a spherical shell: through-wall KSTC/RSTC, 360° surface KSSCCL1/KSSCCL2 with RSSCCL1/RSSCCL2, and semi-elliptical
surface KSSCCE1/KSSCCE2 with RSSCCE1/RSSCCE2.

Sources (supplied 2021 PDF, equations read on the rendered pages):
- 9B.6.1-9B.6.6, Eqs. 9B.203-9B.215 (PDF 554-556), Tables 9B.16-9B.20 (PDF 717-740); G2-G4 for the semi-elliptical crack from 9B.14.3.
- 9C.6.1-9C.6.6 (PDF 794-795): RSTC uses 9C.5.1.1 (Eq. 9C.47), RSSCCL uses 9C.5.4.1 (Eqs. 9C.64-9C.66), RSSCCE uses 9C.5.10.1
  (Eqs. 9C.85/9C.86 with g, Eq. 9C.32); pressure Pm/Pb from Eqs. 9C.109/9C.110; sphere Mt from Eq. 9C.15 (9C.2.3.2(c)) and
  Ms from Eq. 9C.18 with λa (9C.2.3.3(b)).

A stateless calculator in consistent units (US in, psi, psi√in; SI mm, MPa, MPa√m). Interpretations: register EDR-C36 to EDR-C39; transcription EDR-B14.
"""
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path

from .circumferential import g2_g4, membrane_bending, q_factor
from .fad import fad_ordinate
from .interaction_table import InteractionUnavailable, lookup_xi

CALCULATOR_VERSION = '1.0.0'
DATASETS = {'9B.16/9B.17': ('table_9b_16_17_2021.json', '5e359ad15da7b9b63f2b2afa656dde91f420a3dc004c870a3e61f9d49350126e'),
            '9B.18': ('table_9b_18_2021.json', 'e7cf8bb8424a59177671da70300c585afb37d34fb19852df15e9b7eab28bb509'),
            '9B.19': ('table_9b_19_2021.json', '7f554d3ad92ac709b6f9b57a7f53d261849db98a84fc849d2ccf5c39b87cac43'),
            '9B.20': ('table_9b_20_2021.json', '4602bd558d8f176689ededd3edb072d1be2be49a0e4c94cab52f10bb9083d39a')}
MT_LAMBDA_MAX = 40.0   # Eq. 9C.15 increases monotonically to a pole at λ ≈ 46.9 (project limit, EDR-C38)


@lru_cache(maxsize=4)
def _dataset(table):
    filename, expected = DATASETS[table]
    raw = (Path(__file__).parent/'data'/filename).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f'Table {table} dataset integrity check failed.')
    data = json.loads(raw)
    if 'nodes' in data and table != '9B.18':
        data['index'] = {(round(n['t_over_ri'], 9), n['a_over_c'], n['a_over_t']): n for n in data['nodes']}
    elif table == '9B.18':
        data['index'] = {(round(n['t_over_ri'], 9), n['a_over_t']): n for n in data['nodes']}
    return data


def _bracket(axis, value, name, table):
    if not axis[0] - 1e-12 <= value <= axis[-1] + 1e-12:
        raise ValueError(f'{name} = {value:.6g} is outside Table {table} ({axis[0]:.6g} to {axis[-1]:.6g}); extrapolation is not supported.')
    for lo, hi in zip(axis, axis[1:]):
        if lo - 1e-12 <= value <= hi + 1e-12:
            if math.isclose(value, lo, rel_tol=1e-9, abs_tol=1e-12):
                return [(lo, 1.0)]
            if math.isclose(value, hi, rel_tol=1e-9, abs_tol=1e-12):
                return [(hi, 1.0)]
            w = (value - lo)/(hi - lo)
            return [(lo, 1 - w), (hi, w)]
    return [(axis[-1], 1.0)]


def mt_sphere(lam):
    """Eq. 9C.15: through-wall surface correction factor for a sphere (recommended data fit)."""
    if lam > MT_LAMBDA_MAX:
        raise ValueError(f'λ = {lam:.4g} exceeds the Eq. 9C.15 project range (λ ≤ {MT_LAMBDA_MAX:g}); the fit has a pole at λ ≈ 46.9.')
    return (1.0005 + 0.49001*lam + 0.32409*lam**2)/(1.0 + 0.50144*lam - 0.011067*lam**2)


def pressure_pm_pb(p, ri, t):
    """Eqs. 9C.109/9C.110 for internal pressure in a sphere."""
    ro = ri + t
    pm = p*ri**2/(ro**2 - ri**2)
    x = t/ri
    pb = p*ro**3/(ro**3 - ri**3)*(0.75*x - 1.5*x**2 + 2.25*x**3)
    return pm, pb


def kstc_influence(surface, t_over_ri, lam):
    data = _dataset('9B.16/9B.17')
    rows = data['rows']
    axis = [r['t_over_ri'] for r in rows]
    corners = _bracket(axis, t_over_ri, 't/Ri', '9B.16/9B.17')
    limit = min(next(r for r in rows if math.isclose(r['t_over_ri'], v, rel_tol=1e-9))['lambda_max'] for v, _ in corners)
    if lam > limit + 1e-12:
        raise ValueError(f'λ = {lam:.4g} exceeds the project limit λ ≤ {limit:g} for Tables 9B.16/9B.17 at t/Ri = {t_over_ri:.4g} '
                         '(no λ range is printed; the fits stop increasing beyond it, register EDR-C36).')
    g = {'G0': 0.0, 'G1': 0.0, 'Gp': 0.0}
    used = []
    for value, weight in corners:
        row = next(r for r in rows if math.isclose(r['t_over_ri'], value, rel_tol=1e-9))
        for key in g:
            g[key] += weight*sum(a*lam**j for j, a in enumerate(row[surface][key]))
        used.append({'t_over_ri': value, 'label': row['label'], 'weight': weight, 'pdf_page': row['pdf_pages'][surface]})
    return g, {'table': '9B.16' if surface == 'inside' else '9B.17', 'lambda': lam, 'lambda_max': limit, 'corners': used,
               'dataset_sha256': DATASETS['9B.16/9B.17'][1], 'interpolation': data['interpolation']}


def table_9b_18(surface, t_over_ri, a_over_t):
    data = _dataset('9B.18')
    g = [0.0]*5
    used = []
    for t, wt in _bracket(data['axes'][0], t_over_ri, 't/Ri', '9B.18'):
        for a, wa in _bracket(data['axes'][1], a_over_t, 'a/t', '9B.18'):
            node = data['index'][(round(t, 9), a)]
            g = [x + wt*wa*v for x, v in zip(g, node[surface])]
            used.append({'t_over_ri': t, 'a_over_t': a, 'weight': wt*wa, 'g': node[surface], 'pdf_page': node['pdf_page']})
    return g, {'table': '9B.18', 'surface': surface, 'corners': used, 'dataset_sha256': DATASETS['9B.18'][1], 'interpolation': data['interpolation']}


def table_9b_19_20(surface, t_over_ri, a_over_c, a_over_t):
    table = '9B.19' if surface == 'inside' else '9B.20'
    data = _dataset(table)
    axes = data['axes']
    coefficient = {'a0': [0.0]*7, 'a1': [0.0]*7}
    corners = []
    for t, wt in _bracket(axes[0], t_over_ri, 't/Ri', table):
        for c, wc in _bracket(axes[1], a_over_c, 'a/c', table):
            for a, wa in _bracket(axes[2], a_over_t, 'a/t', table):
                node = data['index'].get((round(t, 9), c, a))
                if node is None:
                    raise ValueError(f'Table {table} prints no coefficients for t/Ri = {t:.4g}, a/c = {c:g}; this geometry cannot be interpolated.')
                w = wt*wc*wa
                for k in coefficient:
                    coefficient[k] = [x + w*v for x, v in zip(coefficient[k], node[k])]
                corners.append({'ratios': [t, c, a], 'weight': w, 'pdf_page': node['pdf_page']})
    return coefficient, {'table': table, 'surface': surface, 'corners': corners, 'dataset_sha256': DATASETS[table][1], 'interpolation': data['interpolation']}


def poly(a, beta):
    return sum(v*beta**j for j, v in enumerate(a))


def pressure_bracket(g, ratio, inside):
    """The bracket of Eqs. 9B.208/9B.211 (inside, ratio a/Ri) or 9B.209/9B.212 (outside, ratio a/Ro)."""
    s = -1.0 if inside else 1.0
    return 1.5*g[0] + s*1.5*g[1]*ratio + 3*g[2]*ratio**2 + s*5*g[3]*ratio**3 + 7.5*g[4]*ratio**4


def sphere(spec):
    si = spec.unit_system == 'SI'
    kf = 1/math.sqrt(1000) if si else 1.0
    ri, t, p = spec.inside_radius, spec.thickness, spec.pressure
    ro = ri + t
    t_over_ri = t/ri
    residual = list(spec.residual_profile or [0.0]*5)
    polynomial = spec.loading in ('polynomial', 'membrane_bending')
    inside = spec.surface == 'inside'
    notes = []
    if spec.shape == 'through_wall':
        c = spec.half_length
        lam = 1.818*c/math.sqrt(ri*t)                                                                        # 9B.207 / 9C.7
        root = math.sqrt(math.pi*c)
        if polynomial:
            sm, sb, pc = spec.membrane_stress, spec.bending_stress, spec.crack_face_pressure
        rm, rb = membrane_bending(residual)
        points, lookups = [], []
        for surface in ('inside', 'outside'):
            g, lookup = kstc_influence(surface, t_over_ri, lam)
            lookups.append(lookup)
            if polynomial:
                kp = ((sm + pc)*g['G0'] + sb*(g['G0'] - 2*g['G1']))*root                                    # 9B.203
            else:
                kp = p*ro**2/(ro**2 - ri**2)*g['Gp']*root                                                    # 9B.205
            kr = (rm*g['G0'] + rb*(g['G0'] - 2*g['G1']))*root
            points.append({'position': surface + '_surface', 'g': g, 'kp': kp, 'k_residual': kr, 'fad_length': c})
        pm, pb = (sm, sb) if polynomial else pressure_pm_pb(p, ri, t)
        mt = mt_sphere(lam)                                                                                  # 9C.15
        ref = (pb + math.sqrt(pb**2 + 9*(mt*pm)**2))/3                                                       # 9C.47
        reference = {'branch': 'RSTC', 'pm': pm, 'pb': pb, 'lambda': lam, 'mt': mt, 'sigma_ref': ref,
                     'equations': ['9C.47', '9C.7', '9C.15'] + ([] if polynomial else ['9C.109', '9C.110'])}
        solution, k_equation = 'KSTC / RSTC', '9B.203' if polynomial else '9B.205'
        coefficients = {'tables_9b_16_17': lookups}
        q = None
    else:
        a = spec.depth
        if not 0 < a/t <= 0.8 + 1e-12:
            raise ValueError('Sphere surface-crack solutions require 0 < a/t ≤ 0.8 (9B.6.2.2(c), 9B.6.5.2(d)).')
        alpha_t = a/t
        if polynomial:
            s = list(spec.stress)
            pc = spec.crack_face_pressure if inside else 0.0
            pm, pb = membrane_bending(s)
        else:
            pm, pb = pressure_pm_pb(p, ri, t)
        if spec.shape == '360':
            if not 0.001 - 1e-12 <= t_over_ri <= 1/3 + 1e-9:
                raise ValueError('Table 9B.18 covers 0.001 ≤ t/Ri ≤ 0.3333 (9B.6.2.2(c)).')
            g, lookup = table_9b_18(spec.surface, t_over_ri, alpha_t)
            root = math.sqrt(math.pi*a)
            if polynomial:
                kp = (g[0]*(s[0] + pc) + sum(g[i]*s[i]*alpha_t**i for i in range(1, 5)))*root                 # 9B.210
                k_equation = '9B.210'
            else:
                pre = p*(ro**3 if inside else ri**3)/(ro**3 - ri**3)
                kp = pre*pressure_bracket(g, a/(ri if inside else ro), inside)*root                         # 9B.208 / 9B.209
                k_equation = '9B.208' if inside else '9B.209'
            k_residual = sum(g[i]*residual[i]*alpha_t**i for i in range(5))*root
            points = [{'position': 'deepest', 'g': {f'G{i}': g[i] for i in range(5)}, 'kp': kp, 'k_residual': k_residual, 'fad_length': a}]
            ms = 1/(1 - alpha_t)                                                                              # 9C.65 (EDR-C37)
            ref = (pb + math.sqrt(pb**2 + 9*(ms*pm*(1 - alpha_t)**2)**2))/(3*(1 - alpha_t)**2)                # 9C.64
            reference = {'branch': 'RSSCCL2' if polynomial else 'RSSCCL1', 'pm': pm, 'pb': pb, 'alpha': alpha_t, 'ms': ms, 'sigma_ref': ref,
                         'equations': ['9C.64', '9C.65', '9C.66'] + ([] if polynomial else ['9C.109', '9C.110'])}
            solution = ('KSSCCL2 / RSSCCL2' if polynomial else 'KSSCCL1 / RSSCCL1')
            coefficients = {'table_9b_18': lookup}
            q = None
        else:
            c = spec.half_length
            if not 0.03125 - 1e-12 <= a/c <= 2.0 + 1e-12:
                raise ValueError('Tables 9B.19/9B.20 cover 0.03125 ≤ a/c ≤ 2.0 (9B.6.5.2(d)); the long-crack interpolation of 9B.6.5.2(e) is not implemented.')
            if not 0 <= t_over_ri <= 1/3 + 1e-9:
                raise ValueError('Tables 9B.19/9B.20 cover 0 ≤ t/Ri ≤ 0.3333 (9B.6.5.2(d)).')
            rows, lookup = table_9b_19_20(spec.surface, t_over_ri, a/c, alpha_t)
            q = q_factor(a, c)
            root = math.sqrt(math.pi*a/q)
            points = []
            for position, beta in (('deepest', 1.0), ('surface', 0.0)):
                g0, g1 = poly(rows['a0'], beta), poly(rows['a1'], beta)
                g = [g0, g1, *g2_g4(g0, g1, q, deepest=(position == 'deepest'))]
                if polynomial:
                    kp = (g[0]*(s[0] + pc) + sum(g[i]*s[i]*alpha_t**i for i in range(1, 5)))*root            # 9B.215
                else:
                    pre = p*(ro**3 if inside else ri**3)/(ro**3 - ri**3)
                    kp = pre*pressure_bracket(g, a/(ri if inside else ro), inside)*root                     # 9B.211 / 9B.212
                k_residual = sum(g[i]*residual[i]*alpha_t**i for i in range(5))*root
                points.append({'position': position, 'beta': beta, 'g': {f'G{i}': g[i] for i in range(5)}, 'kp': kp, 'k_residual': k_residual,
                               'fad_length': a if position == 'deepest' else c})
            k_equation = '9B.215' if polynomial else ('9B.211' if inside else '9B.212')
            alpha = alpha_t/(1 + t/c)                                                                         # 9C.86
            lam_a = 1.818*c/math.sqrt(ri*a)                                                                   # 9C.19
            mt = mt_sphere(lam_a)                                                                             # 9C.15 at λa
            ms = 1/(1 - alpha_t + alpha_t/mt)                                                                 # 9C.18
            gg = 1 - 20*(a/(2*c))**0.75*alpha**3                                                              # 9C.32
            ref = (gg*pb + math.sqrt((gg*pb)**2 + 9*(ms*pm*(1 - alpha)**2)**2))/(3*(1 - alpha)**2)            # 9C.85
            reference = {'branch': 'RSSCCE2' if polynomial else 'RSSCCE1', 'pm': pm, 'pb': pb, 'alpha': alpha, 'lambda_a': lam_a, 'mt': mt,
                         'ms': ms, 'g': gg, 'sigma_ref': ref,
                         'equations': ['9C.85', '9C.86', '9C.32', '9C.18', '9C.19', '9C.15'] + ([] if polynomial else ['9C.109', '9C.110'])}
            solution = ('KSSCCE2 / RSSCCE2' if polynomial else 'KSSCCE1 / RSSCCE1')
            coefficients = {'tables_9b_19_20': lookup}
            notes.append('G2–G4 from the 9B.14.3 weight-function relations (deepest point and surface point); K(φ) = K(π − φ) (9B.6.5.2(d)(3)).')
        if pm < 0:
            raise ValueError('Compressive primary membrane stress is outside the reference-stress branch implemented here.')
    if any(pt['kp'] < 0 or pt['k_residual'] < 0 for pt in points):
        raise ValueError('Negative primary or residual stress intensity at a crack-front point is outside the tensile interaction branch implemented here.')
    ref = reference['sigma_ref']
    if not (math.isfinite(ref) and ref > 0):
        raise ValueError('The reference stress is not positive and finite for these inputs.')
    lr = ref/spec.yield_strength
    limit = fad_ordinate(lr) if lr <= spec.lr_max else None
    for pt in points:
        constraint = spec.deepest_constraint if pt['position'] in ('deepest', 'inside_surface') else spec.tip_constraint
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
        pt.update(kp=kp*kf, k_residual=ksr*kf, fad={'effective_length': eff, 'phi0': phi0, 'x': x, 'xi': xi, 'xi_source': source, 'missing': missing,
                                                      'phi': phi, 'kr': kr, 'kr_limit': limit,
                                                      'within_envelope': None if kr is None or limit is None else kr <= limit})
    krs = [pt['fad']['kr'] for pt in points]
    if lr > spec.lr_max or any(k is not None and limit is not None and k > limit for k in krs):
        status = 'outside_envelope'
    elif any(k is None for k in krs):
        status = 'incomplete'
    else:
        status = 'within_envelope'
    governing = max(points, key=lambda pt: pt['fad']['kr'] or 0)['position'] if status != 'incomplete' else None
    notes += ['Pressure forms include crack-face pressure for an inside crack (Eqs. 9B.205, 9B.208, 9B.211); an outside crack has none.',
              'Residual stress enters through G0–G4 (surface cracks) or its membrane and bending equivalents (through-wall crack); no crack-face pressure.',
              'Applicability, load classification, toughness basis and engineering review are not established by this calculator.']
    return {'calculator_version': CALCULATOR_VERSION, 'solution': solution, 'shape': spec.shape, 'surface': spec.surface if spec.shape != 'through_wall' else 'through',
            'loading': spec.loading, 'k_equation': k_equation, 'q': q, 't_over_ri': t_over_ri, 'a_over_t': (spec.depth/t if spec.shape != 'through_wall' else None),
            'a_over_c': (spec.depth/spec.half_length if spec.shape == 'semi_elliptical' else None), 'points': points,
            'k_unit': 'MPa√m' if si else 'psi√in', 'stress_unit': 'MPa' if si else 'psi', 'length_unit': 'mm' if si else 'in',
            'reference_stress': reference, 'lr': lr, 'lr_max': spec.lr_max, 'fad_status': status, 'governing_point': governing,
            'constraints': {'deepest': spec.deepest_constraint, 'surface': spec.tip_constraint}, 'coefficients': coefficients,
            'disposition': 'not_evaluated', 'notes': notes,
            'source_pdf_pages': [554, 555, 556, 776, 777, 787, 790, 794, 795] + {'through_wall': [717, 718], '360': [719, 720], 'semi_elliptical': list(range(721, 741))}[spec.shape]}
