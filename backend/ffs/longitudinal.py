"""Longitudinal semi-elliptical surface cracks in a cylinder: KCSCLE1 (internal pressure; inside Eq. 9B.187, outside Eq. 9B.188) and
KCSCLE2 (fourth-order polynomial, Eq. 9B.193) with RCSCLE1/RCSCLE2 (Eq. 9C.85) and the 9C.14 heavy-wall branch (Eq. 9C.124, Table 9C.2).

Sources (supplied 2021 PDF, equations read on the rendered pages):
- 9B.5.10–9B.5.12 Eqs. 9B.187–9B.193 with Tables 9B.12 (inside) and 9B.13 (outside) (PDF 550–551, 599–632); G2–G4 from the 9B.14.3
  weight-function relations (Eqs. 9B.267–9B.280); Q from Eqs. 9B.15/9B.16; the 9B.5.10.2(e) long-crack blend with Table 9B.10.
- 9C.5.10–9C.5.12 Eqs. 9C.85/9C.86 (PDF 790) with Pm/Pb per 9C.5.1.2(b) (Eqs. 9C.48–9C.50) or 9C.2.2.3 (Eqs. 9C.4/9C.5) and
  Ms per 9C.2.3.3 (Eq. 9C.18 net section, recommended, or Eq. 9C.17 local); 9C.14 Eq. 9C.124 with Table 9C.2 (PDF 799–800, 806–810).

A stateless calculator in the request's consistent units (US: in, psi; SI: mm, MPa). K is reported in psi√in or MPa√m. The main
assessment keeps its own inside-surface Eq. 9B.187 route (backend/ffs/engine.py, backend/ffs/pressure.py); this tool covers the
printed domain of both surfaces (register EDR-C118 to EDR-C120, 0.98.9).
"""
import math

from .circumferential import g2_g4, membrane_bending, poly, q_factor
from .cylinder_tables import lookup_coefficients
from .fad import fad_ordinate
from .heavy_wall import HEAVY_WALL_MIN, lookup_f_ref
from .infinite_crack import lookup as infinite_lookup
from .interaction_table import InteractionUnavailable, lookup_xi
from .pressure import equation_9b_187
from .stress_analysis import mt_cylinder_longitudinal, ms_local, ms_net_section, shell_parameter, shell_parameter_depth

CALCULATOR_VERSION = '1.0.0'   # 1.0.0 (0.98.9): KCSCLE1/KCSCLE2 on both surfaces with RCSCLE1/RCSCLE2 and the 9C.14 heavy-wall branch
LONG_CRACK_LIMIT = 0.03125


def table_9b_12_13(surface, t_over_ri, a_over_c, a_over_t):
    """A0/A1 rows of Table 9B.12 (inside) or 9B.13 (outside) at the entered ratios; for a/c < 0.03125 the 9B.5.10.2(e) long-crack blend
    with the Table 9B.10 values G^L·(2φ/π)^6 (Eqs. 9B.191/9B.192), linear in a/c as for the circumferential tables (EDR-C116)."""
    long_crack = a_over_c < LONG_CRACK_LIMIT - 1e-12
    requested = a_over_c
    a0, a1, lookup = lookup_coefficients(surface, {'t_over_ri': t_over_ri, 'a_over_c': LONG_CRACK_LIMIT if long_crack else a_over_c, 'a_over_t': a_over_t})
    evidence = {'table': lookup['table'], 'surface': surface, 'lookup': lookup}
    if long_crack:
        g_long, long_lookup = infinite_lookup('9B.10', surface, t_over_ri, a_over_t)
        w = requested/LONG_CRACK_LIMIT
        a0 = [w*v for v in a0]
        a1 = [w*v for v in a1]
        a0[6] += (1 - w)*g_long[0]
        a1[6] += (1 - w)*g_long[1]
        evidence['long_crack'] = {'a_over_c': requested, 'weight_table': w, 'g0_long': g_long[0], 'g1_long': g_long[1], 'table_9b_10': long_lookup,
                                  'equations': ['9B.191', '9B.192'],
                                  'note': 'a/c < 0.03125: G0 and G1 blended linearly in a/c between the long-flaw values G^L·(2φ/π)^6 (Table 9B.10) at a/c = 0 '
                                          'and the Table values at a/c = 0.03125 (9B.5.10.2(e); the reading of EDR-C116).'}
    return {'a0': a0, 'a1': a1}, evidence


def equation_9b_188(pressure, ri, t, a, q, gi):
    """Outside-surface pressure K (Eq. 9B.188): p·Ri²/(Ro² − Ri²)·[2G0 + 2G1(a/Ro) + 3G2(a/Ro)² + 4G3(a/Ro)³ + 5G4(a/Ro)⁴]·√(πa/Q); no crack-face pressure."""
    ro = ri + t
    ratio = a/ro
    terms = [2*gi[0], 2*gi[1]*ratio, 3*gi[2]*ratio**2, 4*gi[3]*ratio**3, 5*gi[4]*ratio**4]
    multiplier = pressure*ri**2/(t*(2*ri + t))                   # Ro² − Ri² = t(2Ri + t)
    bracket = math.fsum(terms)
    value = multiplier*bracket*math.sqrt(math.pi*a/q)
    if not all(math.isfinite(v) for v in [*terms, multiplier, bracket, value]):
        raise ValueError('Pressure solution exceeds the supported numerical range.')
    return value, {'a_over_ro': ratio, 'terms': terms, 'bracket': bracket}


def rcscle(spec, pm, pb, c):
    """Eq. 9C.85 with α (9C.86), g (9C.32) and Ms per 9C.2.3.3: net section (9C.18, Mt at λa by 9C.8/9C.19, recommended by 9C.23) or local (9C.17, Mt at λ by 9C.7/9C.8)."""
    ri, t, a = spec.inside_radius, spec.thickness, spec.depth
    at = a/t
    alpha = at/(1 + t/c)                                                                      # 9C.86
    if spec.ms_method == 'local':
        lam = shell_parameter(c, ri, t)                                                       # 9C.7
        mt = mt_cylinder_longitudinal(lam, 'fit')                                             # 9C.8
        ms = ms_local(at, mt, spec.c_factor)                                                  # 9C.17
        ms_eq = ['9C.7', '9C.8', '9C.17']
    else:
        lam = shell_parameter_depth(c, ri, a)                                                 # 9C.19
        mt = mt_cylinder_longitudinal(lam, 'fit')                                             # 9C.8 at λa
        ms = ms_net_section(at, mt)                                                           # 9C.18
        ms_eq = ['9C.19', '9C.8', '9C.18']
    g = 1 - 20*(a/(2*c))**0.75*alpha**3                                                       # 9C.32
    ref = (g*pb + math.sqrt((g*pb)**2 + 9*(ms*pm*(1 - alpha)**2)**2))/(3*(1 - alpha)**2)       # 9C.85
    return {'branch': 'RCSCLE1' if spec.loading == 'pressure' else 'RCSCLE2', 'pm': pm, 'pb': pb, 'alpha': alpha, 'lambda': lam, 'mt': mt,
            'ms': ms, 'ms_method': spec.ms_method, 'g': g, 'sigma_ref': ref,
            'equations': (['9C.48', '9C.49' if spec.surface == 'inside' else '9C.50'] if spec.loading == 'pressure' else ['9C.4', '9C.5']) + ['9C.85', '9C.86', '9C.32'] + ms_eq}


def heavy_wall_reference(spec):
    """9C.14 for pressure loading: σref = F_ref·p (Eq. 9C.124) from Table 9C.2 (internal or external column), 1 ≤ t/Ri ≤ 3."""
    ri, t, a, c, p = spec.inside_radius, spec.thickness, spec.depth, spec.half_length, spec.pressure
    f_ref, lookup = lookup_f_ref({'t_over_ri': t/ri, 'a_over_c': a/c, 'a_over_t': a/t}, spec.surface)
    return {'branch': f"heavy_wall_9c124 (Table 9C.2, {lookup['column']})", 'f_ref': f_ref, 'sigma_ref': f_ref*p, 'equations': ['9C.124', 'Table 9C.2'],
            'lookup': lookup, 'note': 'σref = F_ref·p (Eq. 9C.124); F_ref includes the crack-face pressure for an inside crack and none for an outside crack (9C.14.1).'}


def _limit(clause, condition, value, satisfied, note=''):
    return {'clause': clause, 'condition': condition, 'value': value, 'satisfied': bool(satisfied), 'note': note}


def solution_limits(spec, reference, lookup):
    """The printed notes of 9B.5.10.2 (inherited by 9B.5.11.2/9B.5.12.2) and 9C.5.10.2 (inherited by 9C.5.11.2/9C.5.12.2) evaluated for the inputs."""
    ri, t, a, c = spec.inside_radius, spec.thickness, spec.depth, spec.half_length
    at, tr, ac = a/t, t/ri, a/c
    polynomial = spec.loading == 'polynomial'
    heavy = 'heavy_wall' in reference['branch']
    return [_limit('9B.5.10.2(a)', 'component and crack geometry of Figure 9B.15', spec.surface, True, 'drawn with the result'),
            _limit('9B.5.10.2(b)', 'G0, G1 from Table 9B.12 (inside) or 9B.13 (outside) by Eqs. 9B.189/9B.190; G2–G4 by 9B.14.3', lookup['table'], True,
                   'Eqs. 9B.267–9B.280 at the deepest and surface points'),
            _limit('9B.5.10.2(c)', 'Q by Eq. 9B.15 (a ≤ c) or 9B.16 (a > c) (printed as "9B.14 or 9B.16")', ac, True, '9B.16 (a > c)' if ac > 1 else '9B.15'),
            _limit('9B.5.10.2(d)(1)', '0 ≤ a/t ≤ 0.8', at, 0 <= at <= 0.8 + 1e-12),
            _limit('9B.5.10.2(d)(2)', '0.03125 ≤ a/c ≤ 2.0 (below 0.03125: the long-crack interpolation of note (e))', ac, ac <= 2.0 + 1e-12,
                   'long-crack blend applied (EDR-C116 reading)' if lookup.get('long_crack') else ''),
            _limit('9B.5.10.2(d)(3)', 'φ ≤ π/2; K(φ) = K(π − φ) for π/2 < φ ≤ π', 'deepest π/2, surface 0', True, 'both crack tips by symmetry'),
            _limit('9B.5.10.2(d)(4)', '0 ≤ t/Ri ≤ 3.0', tr, 0 <= tr <= 3.0 + 1e-12),
            _limit('9B.5.10.2(e)', 'a/c < 0.03125: interpolate between the tables and G^L·(2φ/π)^6 from Table 9B.10 (Eqs. 9B.191/9B.192)', ac, True,
                   'applied' if lookup.get('long_crack') else 'not needed'),
            _limit('9B.5.11.2(b)', 'polynomial coefficients per 9B.2.2.3 (x from the cracked surface)', spec.loading, True,
                   'supplied by the engineer' if polynomial else 'not used (pressure form)'),
            _limit('9C.5.10.2(b)', 'Pm, Pb per 9C.5.1.2(b): pressure Pm = pRi/t, Pb = p/2 inside, −p/2 outside (Eqs. 9C.48–9C.50); polynomial by Eqs. 9C.4/9C.5',
                   reference['branch'], True, 'context only: Eq. 9C.124 uses F_ref·p' if heavy else ''),
            _limit('9C.5.10.2(c)', 'Ms for a surface crack in a cylinder per 9C.2.3.3 (net section Eq. 9C.18 recommended by 9C.23; local Eq. 9C.17 optional)',
                   spec.ms_method, True, 'not used by the heavy-wall branch' if heavy else ('C = %g' % spec.c_factor if spec.ms_method == 'local' else '')),
            _limit('9C.14', 'heavy-wall cylinder 1 ≤ t/Ri ≤ 3 under pressure: σref = F_ref·p with Table 9C.2 (inside and outside columns)', tr, True,
                   'applied' if heavy else ('pressure loading only: 9C.85 used for the polynomial form' if tr >= HEAVY_WALL_MIN - 1e-12 else 'not needed'))]


def longitudinal(spec):
    si = spec.unit_system == 'SI'
    kf = 1/math.sqrt(1000) if si else 1.0
    ri, t, a, c, p = spec.inside_radius, spec.thickness, spec.depth, spec.half_length, spec.pressure
    ro = ri + t
    inside = spec.surface == 'inside'
    t_over_ri = t/ri
    if not 0 < a/t <= 0.8 + 1e-12:
        raise ValueError('KCSCLE1/KCSCLE2 require 0 < a/t ≤ 0.8 (9B.5.10.2(d)(1)).')
    if a/c > 2.0 + 1e-12:
        raise ValueError('Tables 9B.12/9B.13 cover 0.03125 ≤ a/c ≤ 2.0 (9B.5.10.2(d)(2)); below 0.03125 the long-crack interpolation of note (e) applies.')
    if not 0 <= t_over_ri <= 3.0 + 1e-12:
        raise ValueError('Tables 9B.12/9B.13 cover 0 ≤ t/Ri ≤ 3.0 (9B.5.10.2(d)(4)).')
    polynomial = spec.loading == 'polynomial'
    residual = list(spec.residual_profile or [0.0]*5)
    rows, lookup = table_9b_12_13(spec.surface, t_over_ri, a/c, a/t)
    q = q_factor(a, c)
    root = math.sqrt(math.pi*a/q)
    notes = []
    points = []
    for position, beta in (('deepest', 1.0), ('surface', 0.0)):
        g0, g1 = poly(rows['a0'], beta), poly(rows['a1'], beta)                                 # 9B.189 / 9B.190
        g2, g3, g4 = g2_g4(g0, g1, q, deepest=(position == 'deepest'))                           # 9B.14.3
        gs = [g0, g1, g2, g3, g4]
        if polynomial:
            s = list(spec.stress)
            pc = spec.crack_face_pressure if inside else 0.0
            kp = (g0*(s[0] + pc) + sum(gs[i]*s[i]*(a/t)**i for i in range(1, 5)))*root            # 9B.193
            evidence = {'crack_face_pressure': pc}
        elif inside:
            kp, evidence = equation_9b_187(p, ri, t, a, q, gs)                                   # 9B.187
        else:
            kp, evidence = equation_9b_188(p, ri, t, a, q, gs)                                   # 9B.188
        k_residual = sum(gs[i]*residual[i]*(a/t)**i for i in range(5))*root
        points.append({'position': position, 'beta': beta, 'g': {f'G{i}': gs[i] for i in range(5)}, 'kp': kp, 'k_residual': k_residual,
                       'fad_length': a if position == 'deepest' else c, 'equation': evidence})
    if polynomial:
        s = list(spec.stress)
        pm, pb = membrane_bending(s)                                                             # 9C.4 / 9C.5
        sigma = {'sigma': s, 'crack_face_pressure': spec.crack_face_pressure if inside else 0.0}
        k_equation = '9B.193'
        if pm < 0:
            raise ValueError('Compressive primary membrane stress is outside the reference-stress branch implemented here.')
        reference = rcscle(spec, pm, pb, c)
        if t_over_ri >= HEAVY_WALL_MIN - 1e-12:
            notes.append('t/Ri ≥ 1 with a polynomial stress: the 9C.14 heavy-wall reference stress (Table 9C.2) is given for internal pressure only; Eq. 9C.85 is used.')
    else:
        pm, pb = p*ri/t, (p/2 if inside else -p/2)                                               # 9C.48, 9C.49 / 9C.50
        sigma = {'pm': pm, 'pb': pb, 'crack_face_pressure': p if inside else 0.0}
        k_equation = '9B.187' if inside else '9B.188'
        if t_over_ri >= HEAVY_WALL_MIN - 1e-12:
            reference = heavy_wall_reference(spec)                                               # 9C.124 with Table 9C.2
            reference.update(pm=pm, pb=pb)
            notes.append(f"t/Ri ≥ 1: the 9C.14 heavy-wall reference stress σref = F_ref·p with Table 9C.2 ({'internal' if inside else 'external'} column); Pm, Pb and Ms are context only.")
        else:
            reference = rcscle(spec, pm, pb, c)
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
    notes += ['Crack-face pressure is included once for an inside crack (in Eq. 9B.187 or as pc in Eq. 9B.193); an outside crack has none.',
              'K at the deepest point (φ = π/2) and at the surface point (φ = 0); the second tip is the same by symmetry (9B.5.10.2(d)(3)).',
              'Residual stress enters through G0–G4 only (no crack-face pressure).',
              'The main assessment keeps its inside-surface Eq. 9B.187 route; this tool covers both surfaces, a/c to 2.0 and the long-crack blend (EDR-C118).',
              'Applicability, load classification, toughness basis and engineering review are not established by this calculator.']
    solution = f"KCSCLE{'2' if polynomial else '1'} / RCSCLE{'2' if polynomial else '1'}"
    pages = sorted({550, 551, 790, 799, 800} | {corner['pdf_page'] for corner in lookup['lookup']['corners']}
                   | ({corner['pdf_page'] for corner in reference['lookup']['corners']} if 'lookup' in reference else set()))
    return {'calculator_version': CALCULATOR_VERSION, 'solution': solution, 'limits': solution_limits(spec, reference, lookup), 'surface': spec.surface,
            'loading': spec.loading, 'k_equation': k_equation, 'q': q, 't_over_ri': t_over_ri, 'a_over_t': a/t, 'a_over_c': a/c,
            'points': points, 'k_unit': 'MPa√m' if si else 'psi√in', 'stress_unit': 'MPa' if si else 'psi', 'length_unit': 'mm' if si else 'in',
            'stresses': sigma, 'reference_stress': reference, 'lr': lr, 'lr_max': spec.lr_max, 'fad_status': status, 'governing_point': governing,
            'constraints': {'deepest': spec.deepest_constraint, 'surface': spec.tip_constraint}, 'coefficients': {'table_9b_12_13': lookup},
            'disposition': 'not_evaluated', 'notes': notes, 'source_pdf_pages': pages}
