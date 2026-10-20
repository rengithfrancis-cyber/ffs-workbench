"""Embedded cracks: infinite length KPECL/RPECL and elliptical KPECE1/RPECE1 (membrane and bending) and KPECE2/RPECE2 (polynomial)
in plates, and the same solutions for cylinders and spheres (KCECLL, KCECCL, KCECLE, KCECCE, KSECCL, KSECCE), which 9B.5.16-9B.5.19
and 9B.6.8/9B.6.9 refer to 9B.3.7/9B.3.9 (with fw = 1 for Ri/t >= 5, 9B.3.7.2(f), 9B.3.8.2(e), 9B.3.9.2(g)).

Sources (supplied 2021 PDF, read on the rendered pages): 9B.3.7 Eq. 9B.71 with Table 9B.4; 9B.3.8 Eqs. 9B.72-9B.89; 9B.3.9 Eqs. 9B.90-9B.96
with Table 9B.5 (PDF 536-539, 584-590); 9C.3.7-9C.3.9 Eqs. 9C.35-9C.40 and 9C.5.16-9C.5.19 (PDF 783, 793).

Geometry (Figures 9B.3-9B.6): x is measured from the reference surface; d1 is the distance from that surface to the crack centre line,
d2 = t - d1; the crack height is 2a. Point A is the crack tip nearer x = 0 (β = -1, φ = -π/2), point B the tip nearer x = t (β = +1),
point C the end of the crack length (φ = 0). σb is positive in tension at x = t (Figure 9B.6). Interpretations: register EDR-A19,
EDR-B16, EDR-C48 to EDR-C51.
"""
from functools import lru_cache
from math import comb
import hashlib
import json
import math
from pathlib import Path

from .circumferential import membrane_bending
from .fad import fad_ordinate
from .interaction_table import InteractionUnavailable, lookup_xi

CALCULATOR_VERSION = '1.1.0'   # 1.1.0 (0.98.5): the printed limits recorded with every result; reversed_field reported for Figure 9B.4
DATASETS = {'9B.4': ('table_9b_4_2021.json', 'b6a3aa952667c3fa95baaec5f076d857547fba22487b2dc80e783f638a13d24e'),
            '9B.5': ('table_9b_5_2021.json', 'ec185630d3a2436f05fe46238ed30f4186fdbebb1926e168e010ccf9f9014659')}
SOLUTIONS = {('plate', 'infinite'): 'KPECL', ('plate', 'elliptical'): None, ('cylinder_longitudinal', 'infinite'): 'KCECLL',
             ('cylinder_circumferential', 'infinite'): 'KCECCL', ('cylinder_longitudinal', 'elliptical'): 'KCECLE',
             ('cylinder_circumferential', 'elliptical'): 'KCECCE', ('sphere', 'infinite'): 'KSECCL', ('sphere', 'elliptical'): 'KSECCE'}


@lru_cache(maxsize=2)
def _dataset(table):
    filename, expected = DATASETS[table]
    raw = (Path(__file__).parent/'data'/filename).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f'Table {table} dataset integrity check failed.')
    data = json.loads(raw)
    key = ('d1_over_t', 'a_over_d1') if table == '9B.4' else ('a_over_c', 'd1_over_t', 'a_over_d1')
    data['index'] = {tuple(n[k] for k in key): n for n in data['nodes']}
    return data


def _bracket(axis, value, name, table):
    if not axis[0] - 1e-9 <= value <= axis[-1] + 1e-9:
        raise ValueError(f'{name} = {value:.6g} is outside Table {table} ({axis[0]:g} to {axis[-1]:g}); extrapolation is not supported.')
    for lo, hi in zip(axis, axis[1:]):
        if lo - 1e-9 <= value <= hi + 1e-9:
            if math.isclose(value, lo, rel_tol=1e-9, abs_tol=1e-12):
                return [(lo, 1.0)]
            if math.isclose(value, hi, rel_tol=1e-9, abs_tol=1e-12):
                return [(hi, 1.0)]
            w = (value - lo)/(hi - lo)
            return [(lo, 1 - w), (hi, w)]
    return [(axis[-1], 1.0)]


def table_9b_4(d1_over_t, a_over_d1):
    data = _dataset('9B.4')
    g = {'A': [0.0]*5, 'B': [0.0]*5}
    corners = []
    for d, wd in _bracket(data['axes'][0], d1_over_t, 'd1/t', '9B.4'):
        for r, wr in _bracket(data['axes'][1], a_over_d1, 'a/d1', '9B.4'):
            node = data['index'][(d, r)]
            for p in g:
                g[p] = [x + wd*wr*v for x, v in zip(g[p], node[p])]
            corners.append({'d1_over_t': d, 'a_over_d1': r, 'weight': wd*wr, 'A': node['A'], 'B': node['B']})
    return g, {'table': '9B.4', 'pdf_page': 584, 'corners': corners, 'dataset_sha256': DATASETS['9B.4'][1], 'interpolation': data['interpolation']}


def table_9b_5(a_over_c, d1_over_t, a_over_d1):
    data = _dataset('9B.5')
    rows = [[0.0]*7 for _ in range(5)]
    corners = []
    for c, wc in _bracket(data['axes'][0], a_over_c, 'a/c', '9B.5'):
        for d, wd in _bracket(data['axes'][1], d1_over_t, 'd1/t', '9B.5'):
            for r, wr in _bracket(data['axes'][2], a_over_d1, 'a/d1', '9B.5'):
                node = data['index'][(c, d, r)]
                w = wc*wd*wr
                rows = [[x + w*v for x, v in zip(row, nrow)] for row, nrow in zip(rows, node['a'])]
                corners.append({'ratios': [c, d, r], 'weight': w, 'pdf_page': node['pdf_page']})
    return rows, {'table': '9B.5', 'corners': corners, 'dataset_sha256': DATASETS['9B.5'][1], 'interpolation': data['interpolation']}


def reverse(coefficients):
    """Coefficients of σ(t - x) in powers of x/t (the reversed stress field of 9B.3.7.2(d)(2))."""
    return [sum(coefficients[i]*comb(i, k) for i in range(k, 5))*(-1)**k for k in range(5)]


def crack_centre_terms(s, d1_over_t, a_over_t):
    """The bracketed stress terms of Eqs. 9B.71/9B.90: the Taylor expansion of σ(x) about the crack centre x = d1."""
    r = d1_over_t
    return [s[0] + s[1]*r + s[2]*r**2 + s[3]*r**3 + s[4]*r**4,
            (s[1] + 2*s[2]*r + 3*s[3]*r**2 + 4*s[4]*r**3)*a_over_t,
            (s[2] + 3*s[3]*r + 6*s[4]*r**2)*a_over_t**2,
            (s[3] + 4*s[4]*r)*a_over_t**3,
            s[4]*a_over_t**4]


def _h(kind, al, b):
    if kind == 1:
        return 1 + (-0.04 + 0.085/(0.34 + al))*b**2 + (0.05 - 0.03*al)*b**4      # 9B.80
    if kind == 2:
        return 1 + (-0.03 + 0.075/(0.3 + al))*b**2 + (0.08 - 0.024/(0.1 + al))*b**4   # 9B.81
    return 1 + (-0.06 + 0.07/(0.25 + al))*b**2 + (0.643 - 0.343*al)*b**4         # 9B.82


def kpece1_factors(a, c, t, d1, phi, fw):
    """Eqs. 9B.75-9B.89 at φ. Mb carries the sign that makes positive σb (tension at x = t, Eq. 9B.73, Figure 9B.6) raise K at
    point B (φ = +π/2); the printed leading minus sign of Eq. 9B.86 is inconsistent with that convention (register EDR-A19)."""
    d2 = t - d1
    al, b1, b2 = a/c, a/d1, a/d2                                                              # 9B.83-9B.85
    s = math.sin(phi)
    h90 = _h(1, al, b1)*_h(3, al, b2)                                                         # 9B.77
    h0 = _h(2, al, b1)*_h(2, al, b2)                                                          # 9B.78
    h270 = _h(3, al, b1)*_h(1, al, b2)                                                        # 9B.79
    h_phi = 0.5*s**2*(h90*(1 + s) + h270*(1 - s)) + h0*math.cos(phi)**2                       # 9B.76
    f_phi = (al**2*math.cos(phi)**2 + s**2)**0.25                                             # 9B.24 (a/c < 1)
    mm = h_phi*f_phi*fw                                                                       # 9B.75
    f90 = 1 + math.exp(-1.9249 - 3.9087*al**0.5 + 4.1067*b2**3)                               # 9B.88
    f270 = 1 + math.exp(-1.9249 - 3.9087*al**0.5 + 4.1067*b1**3)                              # 9B.89
    f_beta = (f270 + f90)/2 - ((f270 - f90)/2)*s                                              # 9B.87
    mb = (0.5 + 0.2591*al**1.5 - 0.09189*al**2.5)*f_phi*fw*f_beta*s                           # 9B.86 (sign, EDR-A19)
    return {'h90': h90, 'h0': h0, 'h270': h270, 'h_phi': h_phi, 'f_phi': f_phi, 'f90': f90, 'f270': f270, 'f_beta': f_beta, 'mm': mm, 'mb': mb}


def embedded_reference(spec, pm_x0, pb_x0):
    """Eq. 9C.35 with the ligament to the nearer surface; Pb is the bending stress in tension at that surface (register EDR-C50)."""
    t, a, d1, w = spec.thickness, spec.depth, spec.d1, spec.half_width
    near = min(d1, t - d1)
    pb = pb_x0 if d1 <= t/2 else -pb_x0
    d = near - a                                                                               # 9C.36 / 9C.38 (nearer surface)
    if spec.shape == 'infinite':
        alpha = 2*a/t                                                                          # 9C.37
        eq_alpha = '9C.37'
    elif w is None or w >= spec.half_length + t:
        alpha = (2*a/t)/(1 + t/spec.half_length)                                               # 9C.39 / 9C.108
        eq_alpha = '9C.39'
    else:
        alpha = (2*a/t)*(spec.half_length/w)                                                   # 9C.40
        eq_alpha = '9C.40'
    pm = pm_x0
    x = pb + 3*pm*alpha
    den = (1 - alpha)**2 + 4*d*alpha/t
    ref = (x + math.sqrt(x**2 + 9*pm**2*den))/(3*den)                                          # 9C.35
    return {'branch': 'RPECL' if spec.shape == 'infinite' else 'RPECE', 'pm': pm, 'pb': pb, 'd': d, 'alpha': alpha, 'denominator': den,
            'sigma_ref': ref, 'equations': ['9C.35', '9C.36' if spec.shape == 'infinite' else '9C.38', eq_alpha]}


def embedded(spec):
    si = spec.unit_system == 'SI'
    kf = 1/math.sqrt(1000) if si else 1.0
    t, a, d1 = spec.thickness, spec.depth, spec.d1
    plate = spec.component == 'plate'
    if not plate:
        if spec.inside_radius is None or spec.inside_radius/t < 5 - 1e-12:
            raise ValueError('The embedded-crack solutions apply to cylinders and spheres when Ri/t ≥ 5 (9B.3.7.2(f), 9B.3.9.2(g)).')
        if spec.half_width is not None:
            raise ValueError('The finite-width factor applies to plates only; for cylinders and spheres fw = 1.')
    if not 0 < a < min(d1, t - d1):
        raise ValueError('The embedded crack must lie inside the wall: 0 < a < d1 and a < t − d1 (2a is the crack height, d1 the depth of its centre).')
    if not 0.1 - 1e-12 <= d1/t <= 0.9 + 1e-12:
        raise ValueError('Embedded-crack solutions require 0.1 ≤ d1/t ≤ 0.9 (9B.3.7.2(d), 9B.3.9.2(e)).')
    residual = list(spec.residual_profile or [0.0]*5)
    secondary = list(getattr(spec, 'secondary_profile', None) or [0.0]*5)   # engine use only (EDR-C52)
    reversed_field = d1/t > 0.5
    d1_eff = (t - d1)/t if reversed_field else d1/t
    notes = []
    if spec.loading == 'membrane_bending':
        sm, sb = spec.membrane_stress, spec.bending_stress
        primary = [sm - sb, 2*sb, 0.0, 0.0, 0.0]                                                 # linear field, σb in tension at x = t
    else:
        primary = list(spec.stress)
    pc = spec.crack_face_pressure
    pm_x0, pb_x0 = membrane_bending(primary)                                                  # 9C.4 / 9C.5 (Pb in tension at x = 0)

    def polynomial_points(rows_or_g, factor):
        """K at A and B (and C for the elliptical crack) from G and the crack-centre stress terms, with the field reversed if needed."""
        prim = reverse(primary) if reversed_field else primary
        res = reverse(residual) if reversed_field else residual
        sec = reverse(secondary) if reversed_field else secondary
        tp = crack_centre_terms(prim, d1_eff, a/t)
        tp[0] += pc
        tr = crack_centre_terms(res, d1_eff, a/t)
        ts = crack_centre_terms(sec, d1_eff, a/t)
        out = {}
        for name, beta in (('A', -1.0), ('B', 1.0), ('C', 0.0)):
            if spec.shape == 'infinite':
                if name == 'C':
                    continue
                g = rows_or_g[name]
            else:
                g = [sum(v*beta**j for j, v in enumerate(row)) for row in rows_or_g]
            out[name] = (g, sum(gi*x for gi, x in zip(g, tp))*factor, sum(gi*x for gi, x in zip(g, tr))*factor, sum(gi*x for gi, x in zip(g, ts))*factor)
        if reversed_field:   # the reversed frame's A is the original B and vice versa
            out['A'], out['B'] = out['B'], out['A']
        return out

    if spec.shape == 'infinite':
        g, lookup = table_9b_4(d1_eff, a/(d1_eff*t))
        root = math.sqrt(math.pi*a)
        pts = polynomial_points(g, root)                                                       # 9B.71
        points = [{'position': name, 'g': {f'G{i}': pts[name][0][i] for i in range(5)}, 'kp': pts[name][1], 'k_residual': pts[name][2],
                   'k_secondary': pts[name][3], 'fad_length': a} for name in ('A', 'B')]
        k_equation = '9B.71'
        coefficients = {'table_9b_4': lookup}
        q = fw = None
    else:
        c = spec.half_length
        if not 0 < a/c <= 1.0 + 1e-12:
            raise ValueError('Elliptical embedded-crack solutions require 0 < a/c ≤ 1.0 (9B.3.8.2(d), 9B.3.9.2(e)).')
        if plate and spec.half_width is not None and not c/spec.half_width < 1:
            raise ValueError('Elliptical embedded-crack solutions require c/W < 1.')
        q = 1 + 1.464*(a/c)**1.65                                                              # 9B.15
        if plate and spec.half_width is not None:
            arg = math.pi*c/(2*spec.half_width)*math.sqrt(a/t)
            if arg >= math.pi/2:
                raise ValueError('The finite-width factor (Eq. 9B.19) is undefined for this width.')
            fw = math.sqrt(1/math.cos(arg))                                                    # 9B.19
        else:
            fw = 1.0
        root = math.sqrt(math.pi*a/q)
        need_table = spec.loading == 'polynomial' or any(residual) or any(secondary)
        rows = lookup = None
        if need_table:
            if a/c < 0.125 - 1e-12:
                raise ValueError('Table 9B.5 starts at a/c = 0.125 (9B.3.9.2(e)); the polynomial form and residual stress need it.')
            rows, lookup = table_9b_5(a/c, d1_eff, a/(d1_eff*t))
        pts = polynomial_points(rows, root*fw) if need_table else {}
        points = []
        if spec.loading == 'membrane_bending':
            d2 = t - d1
            if d1 <= t/2 and (d1 - a)/t < 0.2 - 1e-12 or d2 <= t/2 and (d2 - a)/t < 0.2 - 1e-12 or not 0.2 - 1e-12 <= d1/t <= 0.8 + 1e-12:
                raise ValueError('KPECE1 requires (d1 − a)/t ≥ 0.2 and (d2 − a)/t ≥ 0.2 for the nearer surface and 0.2 ≤ d1/t ≤ 0.8 (9B.3.8.2(d)).')
            sme = (sm + pc) + sb*(1 - 2*d2/t)                                                  # 9B.73
            sbe = sb*(2*a/t)                                                                   # 9B.74
            for name, phi in (('A', -math.pi/2), ('B', math.pi/2), ('C', 0.0)):
                f = kpece1_factors(a, c, t, d1, phi, fw)
                kr = pts[name][2] if pts else 0.0
                points.append({'position': name, 'g': {'Mm': f['mm'], 'Mb': f['mb'], **({f'G{i}': pts[name][0][i] for i in range(5)} if pts else {})},
                               'factors': f, 'kp': (f['mm']*sme + f['mb']*sbe)*root, 'k_residual': kr, 'k_secondary': pts[name][3] if pts else 0.0,
                               'fad_length': c if name == 'C' else a})   # 9B.72
            k_equation = '9B.72'
            notes.append('KPECE1: Eqs. 9B.72–9B.89 (σme, σbe from Eqs. 9B.73/9B.74); the Mb sign follows the σb convention of Eq. 9B.73 (EDR-A19).')
        else:
            if a/c < 0.125 - 1e-12:
                raise ValueError('KPECE2 requires 0.125 < a/c ≤ 1.0 (9B.3.9.2(e)).')
            for name in ('A', 'B', 'C'):
                points.append({'position': name, 'g': {f'G{i}': pts[name][0][i] for i in range(5)}, 'kp': pts[name][1], 'k_residual': pts[name][2],
                               'k_secondary': pts[name][3], 'fad_length': c if name == 'C' else a})   # 9B.90
            k_equation = '9B.90'
        coefficients = {**({'table_9b_5': lookup} if lookup else {}), 'fw': fw}
    if reversed_field:
        notes.append('d1/t > 0.5: G from d1/t = 1 − d1/t with the stress field reversed (9B.3.7.2(d)(2), 9B.3.9.2(e)(4), Figure 9B.4); points A and B keep their physical sides.')
    # The printed crack and geometry limits of the selected solution, evaluated for the entered inputs (0.98.5).
    d2 = t - d1
    def _limit(clause, condition, value, satisfied, note=''):
        return {'clause': clause, 'condition': condition, 'value': value, 'satisfied': bool(satisfied), 'note': note}
    limits = [_limit('9B.3.7.2(d)(1) / 9B.3.9.2(e)', '0.1 ≤ d1/t ≤ 0.9', d1/t, 0.1 - 1e-12 <= d1/t <= 0.9 + 1e-12),
              _limit('9B.3.7.2(d)(2) / 9B.3.9.2(e)(4)', 'd1/t > 0.5: use 1 − d1/t and reverse the field', d1/t, True, 'applied' if reversed_field else 'not needed'),
              _limit('9B.3.7.2(e)', 'datum at d1/t = 0 (d1/t ≤ 0.5) or d1/t = 1 (d1/t > 0.5), Figure 9B.4', 'x = t' if reversed_field else 'x = 0', True)]
    if spec.shape != 'infinite':
        limits.append(_limit('9B.3.8.2(d)(4) / 9B.3.9.2(e)', '0 < a/c ≤ 1.0', a/spec.half_length, 0 < a/spec.half_length <= 1.0 + 1e-12))
        limits.append(_limit('9B.3.8.2(d)(5)', '0 < c/W < 1', spec.half_length/spec.half_width if (plate and spec.half_width) else None,
                             (0 < spec.half_length/spec.half_width < 1) if (plate and spec.half_width) else True, '' if (plate and spec.half_width) else 'W → ∞ or shell: fw = 1'))
        if spec.loading == 'membrane_bending':
            limits += [_limit('9B.3.8.2(d)(1)', '(d1 − a)/t ≥ 0.2 when d1 ≤ t/2', (d1 - a)/t, (d1 - a)/t >= 0.2 - 1e-12 if d1 <= t/2 else True, '' if d1 <= t/2 else 'does not apply (d1 > t/2)'),
                       _limit('9B.3.8.2(d)(2)', '(d2 − a)/t ≥ 0.2 when d2 ≤ t/2', (d2 - a)/t, (d2 - a)/t >= 0.2 - 1e-12 if d2 <= t/2 else True, '' if d2 <= t/2 else 'does not apply (d2 > t/2)'),
                       _limit('9B.3.8.2(d)(3)', '0.20 ≤ d1/t ≤ 0.80', d1/t, 0.2 - 1e-12 <= d1/t <= 0.8 + 1e-12),
                       _limit('9B.3.8.2(d)(6)', '−π/2 ≤ φ ≤ π/2', 'A −π/2, C 0, B π/2', True),
                       _limit('9B.3.8.2(b)/(c)', 'σme, σbe per Figure 9B.5; positive σb in tension at x = t (Figure 9B.6)', spec.bending_stress, True,
                              'positive σb' if spec.bending_stress > 0 else ('negative σb' if spec.bending_stress < 0 else 'no bending'))]
        else:
            limits.append(_limit('9B.3.9.2(e)', 'Table 9B.5 from a/c = 0.125', a/spec.half_length, a/spec.half_length >= 0.125 - 1e-12))
    limits.append(_limit('9B.3.7.2(f) / 9B.3.8.2(e) / 9B.3.9.2(g)', 'cylinders and spheres: Ri/t ≥ 5 with fw = 1', (spec.inside_radius/t) if not plate else None,
                         True, 'plate' if plate else 'applied'))
    limits.append(_limit('9C.3.7.2(b) / 9C.3.8.2(b) / 9C.3.9.2(b)', 'Pm, Pb per 9C.2.2.3; d and α per Eqs. 9C.36/9C.37 or 9C.38-9C.40', None, True))
    reference = embedded_reference(spec, pm_x0, pb_x0)
    if reference['pm'] < 0:
        raise ValueError('Compressive primary membrane stress is outside the reference-stress branch implemented here.')
    if any(pt['kp'] < 0 or pt['k_residual'] < 0 or pt.get('k_secondary', 0.0) < 0 for pt in points):
        raise ValueError('Negative primary, secondary or residual stress intensity at a crack-front point is outside the tensile interaction branch implemented here.')
    ref = reference['sigma_ref']
    if not (math.isfinite(ref) and ref > 0):
        raise ValueError('The reference stress is not positive and finite for these inputs.')
    lr = ref/spec.yield_strength
    limit = fad_ordinate(lr) if lr <= spec.lr_max else None
    for pt in points:
        constraint = spec.tip_constraint if pt['position'] == 'C' else spec.deepest_constraint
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
        pt.update(kp=kp*kf, k_residual=ksr*kf, k_secondary=pt.get('k_secondary', 0.0)*kf, fad={'effective_length': eff, 'phi0': phi0, 'x': x, 'xi': xi, 'xi_source': source, 'missing': missing,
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
    component_key = spec.component if spec.component in ('plate', 'sphere') else f'cylinder_{spec.orientation}'
    shell_id = SOLUTIONS[(component_key, spec.shape)]
    method = 'KPECL' if spec.shape == 'infinite' and plate else ('KPECE1' if spec.loading == 'membrane_bending' else 'KPECE2') if plate else shell_id
    plate_method = 'KPECL' if spec.shape == 'infinite' else ('KPECE1' if spec.loading == 'membrane_bending' else 'KPECE2')
    notes += ['Point A is the tip nearer x = 0, point B the tip nearer x = t, point C the end of the crack length (φ = 0).',
              'Crack-face pressure pc is added to the membrane term in K; it is not part of Pm for the reference stress.',
              ('Cylinder or sphere: the plate solution with fw = 1 (Ri/t ≥ 5).' if not plate else
               'Finite width: W is the half-width from the crack centre line.' if spec.half_width else 'Infinite plate width: fw = 1.'),
              'Applicability, load classification, toughness basis and engineering review are not established by this calculator.']
    reference['branch'] = ('R' + method[1:]) if not plate else ('RPECL' if spec.shape == 'infinite' else 'RPECE' + method[-1])
    return {'calculator_version': CALCULATOR_VERSION, 'limits': limits, 'reversed_field': reversed_field, 'solution': f"{method} / {reference['branch']}", 'plate_solution': plate_method, 'component': spec.component,
            'shape': spec.shape, 'loading': spec.loading, 'k_equation': k_equation, 'q': q, 'fw': fw, 'reversed_field': reversed_field,
            'd1_over_t': d1/t, 'a_over_t': a/t, 'a_over_d1': a/min(d1, t - d1), 'a_over_c': (a/spec.half_length if spec.shape == 'elliptical' else None),
            'points': points, 'k_unit': 'MPa√m' if si else 'psi√in', 'stress_unit': 'MPa' if si else 'psi', 'length_unit': 'mm' if si else 'in',
            'reference_stress': reference, 'lr': lr, 'lr_max': spec.lr_max, 'fad_status': status, 'governing_point': governing,
            'constraints': {'tips_a_b': spec.deepest_constraint, 'end_c': spec.tip_constraint}, 'coefficients': coefficients,
            'disposition': 'not_evaluated', 'notes': notes, 'source_pdf_pages': [536, 537, 538, 539, 584, 585, 590, 783, 793]}
