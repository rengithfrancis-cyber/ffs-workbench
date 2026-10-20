"""Plates with holes: KPHTC1/RPHTC1 (through-wall single edge crack), KPHTC2/RPHTC2 (through-wall double edge crack),
KPHSC1/RPHSC1 (semi-elliptical surface crack in the hole bore, membrane) and KPHSC2/RPHSC2 (semi-elliptical corner crack,
membrane and bending).

Sources (supplied 2021 PDF, equations read on the rendered pages): 9B.4.1-9B.4.4 Eqs. 9B.97-9B.156 (PDF 539-545);
9C.4.1-9C.4.4 Eqs. 9C.41-9C.46 with 9C.27/9C.43 (PDF 784-785); Figures 9B.7-9B.10 (PDF 753-755).

Geometry: Rh is the hole radius, c the crack length from the hole edge (through-wall cracks) or the surface half-length;
B is the biaxiality ratio of Figures 9B.7(b)/9B.8(b) (the stress parallel to the crack over the stress normal to it).
The surface and corner solutions are for two symmetric cracks; the one-crack estimate uses Eq. 9B.120 with n = 1 in the
finite-width factor fw as the instruction above Eq. 9B.117 directs ("set n = 2 for two cracks and n = 1 for one crack").
Interpretations: register EDR-C74 to EDR-C76, EDR-C81, EDR-C82. A stateless calculator in consistent units (US in, psi, psi√in; SI mm, MPa, MPa√m).
"""
import math

from .circumferential import q_factor
from .fad import fad_ordinate
from .interaction_table import InteractionUnavailable, lookup_xi

CALCULATOR_VERSION = '1.2.0'   # 1.2.0 (0.98.6): the printed limits and notes recorded with every result
# (F1 numerator, F1 denominator, F2 numerator, F2 denominator, Mb numerator, Mb denominator) rational coefficients by ζ power.
TC = {'tc1': {'f1': ([3.3583, 6.33015, 3.80461], [1, 4.012118, 5.317858]),
              'f2': ([-1.1186, 0.534114, -0.0594921], [1, 2.980567, 4.253003]),
              'mb': ([0, 19.252, 173.83, 60.469], [1.0, 49.254, 139.02, 88.167, -0.44324])},
      'tc2': {'f1': ([3.3633, 3.6393, 0.680967], [1, 3.54903, 0.652471]),
              'f2': ([-1.1152, 0.176708, -0.0112175], [1, 3.220917, 5.047662]),
              'mb': ([0, 17.739, 105.05, 128.16], [1.0, 35.699, 95.850, 130.02, -0.15592])}}


def _rational(num, den, z):
    return sum(v*z**i for i, v in enumerate(num))/sum(v*z**i for i, v in enumerate(den))


def tc_factors(kind, zeta, biaxiality):
    """Eqs. 9B.98-9B.101 (KPHTC1) or 9B.104-9B.107 (KPHTC2): Mm = F1 + B·F2 and the 0.4·rational bending factor."""
    c = TC[kind]
    f1 = _rational(*c['f1'], zeta)
    f2 = _rational(*c['f2'], zeta)
    mb = 0.4*_rational(c['mb'][0], c['mb'][1], zeta)
    return {'zeta': zeta, 'f1': f1, 'f2': f2, 'mm': f1 + biaxiality*f2, 'mb': mb}


def f_phi(a, c, phi):
    """Eq. 9B.24 (a/c ≤ 1) or 9B.29 (a/c > 1)."""
    ac = a/c
    if ac <= 1:
        return (ac**2*math.cos(phi)**2 + math.sin(phi)**2)**0.25
    return ((c/a)**2*math.sin(phi)**2 + math.cos(phi)**2)**0.25


def fw_hole(rh, c, a, t, w, n):
    """Eq. 9B.117 with n cracks; W = None (wide plate) gives 1."""
    if w is None:
        return 1.0
    arg1 = math.pi*rh/(2*w)
    arg2 = math.pi*(2*rh + n*c)/(4*(w - c) + 2*n*c)*math.sqrt(a/t)
    if not (arg1 < math.pi/2 and arg2 < math.pi/2):
        raise ValueError('The finite-width factor (Eq. 9B.117) is undefined for this W; widen the plate or reduce the crack.')
    return math.sqrt(1/(math.cos(arg1)*math.cos(arg2)))


def one_crack_factor(a, c, t, rh):
    """Eq. 9B.120: the one-crack estimate from the two-crack solution."""
    return math.sqrt((4/math.pi + a*c/(2*t*rh))/(4/math.pi + a*c/(t*rh)))


def sc1_mm(a, c, t, rh, w, phi, n):
    """Eqs. 9B.110-9B.119: the KPHSC1 membrane factor at the parametric angle φ."""
    ac, at = a/c, a/t
    m1 = 1.0 if ac <= 1 else math.sqrt(c/a)                                                    # 9B.118 / 9B.119
    m2 = 0.05/(0.11 + ac**1.5)                                                                 # 9B.111
    m3 = 0.29/(0.23 + ac**1.5)                                                                 # 9B.112
    g1 = 1.0 - (at**4*math.sqrt(2.6 - 2*at))/(1.0 + 4*ac)*math.cos(phi)                        # 9B.113
    zeta = 1.0/(1.0 + (c/rh)*math.cos(0.9*phi))                                                # 9B.115
    g2 = (1.0 + 0.358*zeta + 1.425*zeta**2 - 1.578*zeta**3 + 2.156*zeta**4)/(1.0 + 0.08*zeta**2)   # 9B.114
    g3 = 1.0 + 0.1*(1 - math.cos(phi))**2*(1 - at)**10                                         # 9B.116
    fw = fw_hole(rh, c, a, t, w, n)                                                            # 9B.117
    mm = (m1 + m2*at**2 + m3*at**4)*g1*g2*g3*f_phi(a, c, phi)*fw                               # 9B.110
    return {'m1': m1, 'm2': m2, 'm3': m3, 'g1': g1, 'g2': g2, 'g3': g3, 'zeta': zeta, 'fw': fw, 'f_phi': f_phi(a, c, phi), 'mm': mm}


def _sc2_m_g(a, c, t, rh, phi, mu):
    """The Eq. 9B.122 bracket and g-functions with ζ from Eq. 9B.124 at the exponent μ (9B.125 membrane, 9B.139 bending)."""
    ac, at = a/c, a/t
    zeta = 1.0/(1.0 + (c/rh)*math.cos(mu*phi))                                                 # 9B.124
    g2 = (1.0 + 0.358*zeta + 1.425*zeta**2 - 1.578*zeta**3 + 2.156*zeta**4)/(1.0 + 0.13*zeta**2)   # 9B.123
    if ac <= 1:
        m1 = 1.13 - 0.09*ac                                                                    # 9B.126
        m2 = 0.89/(0.2 + ac) - 0.54                                                            # 9B.127
        m3 = 0.5 - 1/(0.65 + ac) + 14*(1 - ac)**24                                             # 9B.128
        g1 = 1 + (0.1 + 0.35*at**2)*(1 - math.sin(phi))**2                                     # 9B.129
        g3 = (1 + 0.04*ac)*(1 + 0.1*(1 - math.cos(phi))**2)*(0.85 + 0.15*at**0.25)             # 9B.130
        g4 = 1 - 0.7*(1 - at)*(ac - 0.2)*(1 - ac)                                              # 9B.131
    else:
        ca = c/a
        m1 = math.sqrt(ca)*(1 + 0.04*ca)                                                       # 9B.132
        m2 = 0.2*ca**4                                                                         # 9B.133
        m3 = -0.11*ca**4                                                                       # 9B.134
        g1 = 1 + (0.1 + 0.35*ca*at**2)*(1 - math.sin(phi))**2                                  # 9B.135
        g3 = (1.13 - 0.09*ca)*(1 + 0.1*(1 - math.cos(phi))**2)*(0.85 + 0.15*at**0.25)          # 9B.136
        g4 = 1.0                                                                               # 9B.137
    return {'bracket': m1 + m2*at**2 + m3*at**4, 'g1': g1, 'g2': g2, 'g3': g3, 'g4': g4, 'zeta': zeta,
            'm1': m1, 'm2': m2, 'm3': m3}


def sc2_factors(a, c, t, rh, w, phi, n):
    """Eqs. 9B.121-9B.156: Mm (μ = 0.85) and Mb = Mm(μ per 9B.139)·H at the angle φ."""
    ac, at = a/c, a/t
    fw = fw_hole(rh, c, a, t, w, n)                                                            # Eq. 9B.117; the clause prints 9B.116 (EDR-C75)
    fphi = f_phi(a, c, phi)
    m = _sc2_m_g(a, c, t, rh, phi, 0.85)                                                       # 9B.125
    mm = m['bracket']*m['g1']*m['g2']*m['g3']*m['g4']*fphi*fw                                  # 9B.122
    mb_base = _sc2_m_g(a, c, t, rh, phi, 0.85 - 0.25*at**0.25)                                 # 9B.139
    mm_mu = mb_base['bracket']*mb_base['g1']*mb_base['g2']*mb_base['g3']*mb_base['g4']*fphi*fw
    if ac <= 1:
        q = 0.2 + ac + 0.6*at                                                                  # 9B.143
        g11 = -0.43 - 0.74*ac - 0.84*ac**2                                                     # 9B.144
        g12 = 1.25 - 1.19*ac + 4.39*ac**2                                                      # 9B.145
        g13 = -1.94 + 4.22*ac - 5.51*ac**2                                                     # 9B.146
        g21 = -1.5 - 0.04*ac - 1.73*ac**2                                                      # 9B.147
        g22 = 1.71 - 3.17*ac + 6.84*ac**2                                                      # 9B.148
        g23 = -1.28 + 2.71*ac - 5.22*ac**2                                                     # 9B.149
    else:
        ca = c/a
        q = 0.2 + ca + 0.6*at                                                                  # 9B.150
        g11 = -2.07 + 0.06*ca                                                                  # 9B.151
        g12 = 4.35 + 0.16*ca                                                                   # 9B.152
        g13 = -2.93 - 0.3*ca                                                                   # 9B.153
        g21 = -3.64 + 0.37*ca                                                                  # 9B.154
        g22 = 5.87 - 0.49*ca                                                                   # 9B.155
        g23 = -4.32 + 0.53*ca                                                                  # 9B.156
    h1 = 1 + g11*at + g12*at**2 + g13*at**3                                                    # 9B.141
    h2 = 1 + g21*at + g22*at**2 + g23*at**3                                                    # 9B.142
    h = h1 + (h2 - h1)*math.sin(phi)**q                                                        # 9B.140
    return {'mm': mm, 'mb': mm_mu*h, 'h': h, 'h1': h1, 'h2': h2, 'q_exp': q, 'fw': fw, 'f_phi': fphi,
            'zeta_m': m['zeta'], 'zeta_b': mb_base['zeta'], 'g_membrane': m, 'g_bending': mb_base}


def hole_reference(kind, a, c, t, pm, pb):
    """RPHTC1/RPHTC2/RPHSC2 by Eq. 9C.27 with the printed α (9C.41/9C.42/9C.46); RPHSC1 by Eq. 9C.43 with 9C.44/9C.45."""
    if kind == 'sc1':
        d = t - c                                                                              # 9C.44
        if d <= 0:
            raise ValueError('RPHSC1 needs c < t (Eq. 9C.44): the surface-crack half-length along the bore reaches the plate face.')
        alpha = (2*c/t)/(1 + t/a)                                                              # 9C.45
        den = (1 - alpha)**2 + 4*d*alpha/t
        ref = (3*pm*alpha + math.sqrt((3*pm*alpha)**2 + 9*pm**2*den))/(3*den)                  # 9C.43
        return {'branch': 'RPHSC1 (Eq. 9C.43)', 'pm': pm, 'pb': 0.0, 'alpha': alpha, 'd': d, 'sigma_ref': ref,
                'equations': ['9C.43', '9C.44', '9C.45']}
    if kind == 'tc1':
        alpha = c/(c + t)                                                                      # 9C.41
    elif kind == 'tc2':
        alpha = 2*c/(2*c + t)                                                                  # 9C.42
    else:
        alpha = 2*a*c/(t*(2*a + t))                                                            # 9C.46
    if alpha >= 1 - 1e-12:
        raise ValueError(f'The reference section has no remaining ligament: α = {alpha:.6g} ≥ 1 '
                         '(α by Eq. 9C.46), so the Eq. 9C.27 reference stress is undefined. '
                         'The crack area equals or exceeds the reference cross-section; reduce a or c.')
    ref = (pb + math.sqrt(pb**2 + 9*pm**2))/(3*(1 - alpha))                                    # 9C.27
    return {'branch': {'tc1': 'RPHTC1 (9C.27, α by 9C.41)', 'tc2': 'RPHTC2 (9C.27, α by 9C.42)',
                       'sc2': 'RPHSC2 (9C.27, α by 9C.46)'}[kind], 'pm': pm, 'pb': pb, 'alpha': alpha, 'sigma_ref': ref,
            'equations': ['9C.27', {'tc1': '9C.41', 'tc2': '9C.42', 'sc2': '9C.46'}[kind]]}


def _limit(clause, condition, value, satisfied, note=''):
    return {'clause': clause, 'condition': condition, 'value': value, 'satisfied': bool(satisfied), 'note': note}


def solution_limits(spec, through):
    """The printed crack and geometry limits and notes of the selected 9B.4 / 9C.4 solution, evaluated for the entered inputs (0.98.6)."""
    kind, t, c, rh, w = spec.kind, spec.thickness, spec.half_length, spec.hole_radius, spec.half_width
    if through:
        clause = '9B.4.1.2' if kind == 'tc1' else '9B.4.2.2'
        figure = '9B.7' if kind == 'tc1' else '9B.8'
        return [_limit(f'{clause}(b)', f'B per Figure {figure}(b) (stress parallel to the crack over the stress normal to it)', spec.biaxiality, True),
                _limit(f'{clause}(c)', 'ζ = c/Rh ≥ 0', c/rh, c/rh >= 0),
                _limit(f'{clause}(c)', 'Rh ≪ plate width (infinite-plate fit; W is not an input)', None, True, 'declared by the use of the solution'),
                _limit(f'{clause}(d) / 9C.4.{1 if kind == "tc1" else 2}.2(b)', 'σm, σb from strength-of-materials stress equations; Pm, Pb per 9C.2.2.3', None, True)]
    a = spec.depth
    at, ac = a/t, a/c
    if kind == 'sc1':
        return [_limit('9B.4.3.2(b)(1)', '0 < a/t < 1', at, 0 < at < 1),
                _limit('9B.4.3.2(b)(2)', '0.2 ≤ a/c ≤ 2.0', ac, 0.2 - 1e-12 <= ac <= 2.0 + 1e-12),
                _limit('9B.4.3.2(b)(3)', '0.5 ≤ Rh/t ≤ 2.0', rh/t, 0.5 - 1e-12 <= rh/t <= 2.0 + 1e-12),
                _limit('9B.4.3.2(b)(4)', '(Rh + c)/W < 0.5', (rh + c)/w if w else None, ((rh + c)/w < 0.5) if w else True, '' if w else 'W → ∞'),
                _limit('9B.4.3.2(b)(5)', '−π/2 ≤ φ ≤ π/2', 'deepest π/2, surface 0', True),
                _limit('9B.4.3.2(c)', 'one crack: Eq. 9B.120 from the two-crack solution', spec.cracks, True, 'applied' if spec.cracks == 'one' else 'two cracks (baseline)'),
                _limit('9B.4.3.2(d) / 9C.4.3.2(b)', 'σm from strength-of-materials stress equations; Pm per 9C.2.2.3; c < t for Eq. 9C.44', c/t, c < t)]
    return [_limit('9B.4.4.2(b)(1)', '0 < a/t ≤ 1.0 for remote tension', at, 0 < at <= 1.0),
            _limit('9B.4.4.2(b)(2)', '0 < a/t ≤ 0.8 for remote bending', at, at <= 0.8 + 1e-12 if spec.bending_stress else True, '' if spec.bending_stress else 'no bending entered'),
            _limit('9B.4.4.2(b)(3)', '0.2 ≤ a/c ≤ 2.0', ac, 0.2 - 1e-12 <= ac <= 2.0 + 1e-12),
            _limit('9B.4.4.2(b)(4)', '0.5 ≤ Rh/t ≤ 2.0', rh/t, 0.5 - 1e-12 <= rh/t <= 2.0 + 1e-12),
            _limit('9B.4.4.2(b)(5)', '(Rh + c)/W < 0.5', (rh + c)/w if w else None, ((rh + c)/w < 0.5) if w else True, '' if w else 'W → ∞'),
            _limit('9B.4.4.2(b)(6)', 'φ ≤ π/2; K(φ) = K(π − φ) beyond', 'deepest π/2, surface 0', True),
            _limit('9B.4.4.2(c)', 'one crack: the Eq. 9B.120 estimate (the clause prints 9B.119, EDR-C75)', spec.cracks, True, 'applied' if spec.cracks == 'one' else 'two cracks (baseline)'),
            _limit('9B.4.4.2(d) / 9C.4.4.2(b)', 'σm, σb from strength-of-materials stress equations; Pm, Pb per 9C.2.2.3; α per Eq. 9C.46', None, True)]


def hole(spec):
    si = spec.unit_system == 'SI'
    kf = 1/math.sqrt(1000) if si else 1.0
    kind, t, c, rh, w = spec.kind, spec.thickness, spec.half_length, spec.hole_radius, spec.half_width
    sm, sb, pc = spec.membrane_stress, spec.bending_stress, spec.crack_face_pressure
    residual = spec.residual_stress
    secondary = getattr(spec, 'secondary_stress', 0.0) or 0.0
    notes = []
    through = kind in ('tc1', 'tc2')
    n = 2 if spec.cracks == 'two' else 1
    if through:
        if w is not None:
            raise ValueError('The through-wall solutions (Eqs. 9B.98–9B.108) are infinite-plate fits; leave the half-width W empty.')
        zeta = c/rh
        f = tc_factors(kind, zeta, spec.biaxiality)
        if f['mm'] <= 0:
            raise ValueError('The biaxiality ratio B makes the membrane factor non-positive; this combination is outside the tensile branch.')
        kp = f['mm']*(sm + pc)*math.sqrt(math.pi*c) + f['mb']*sb*math.sqrt(math.pi*(rh + c))   # 9B.97 / 9B.103
        kr = f['mm']*residual*math.sqrt(math.pi*c)
        ks = f['mm']*secondary*math.sqrt(math.pi*c)
        points = [{'position': 'tip', 'factors': f, 'kp': kp, 'k_residual': kr, 'k_secondary': ks, 'fad_length': c}]
        q = None
        if spec.cracks == 'one' and kind == 'tc2':
            raise ValueError('KPHTC2 is the double-edge-crack solution; select the single-edge solution (KPHTC1) for one crack.')
        if spec.cracks == 'two' and kind == 'tc1':
            raise ValueError('KPHTC1 is the single-edge-crack solution; select the double-edge solution (KPHTC2) for two cracks.')
        notes.append(f'Mm = F1 + B·F2 with the entered biaxiality ratio B = {spec.biaxiality:g} (Figures 9B.7(b)/9B.8(b)); B = 0 is uniaxial.')
        notes.append('The bending term uses √(π(Rh + c)) as printed (Eqs. 9B.97/9B.103).')
    else:
        a = spec.depth
        at, ac = a/t, a/c
        if not 0 < at < 1 - 1e-12:
            raise ValueError('The hole surface and corner solutions require 0 < a/t < 1 (9B.4.3.2(b)/9B.4.4.2(b)).')
        if kind == 'sc2' and sb != 0 and at > 0.8 + 1e-12:
            raise ValueError('KPHSC2 under remote bending requires a/t ≤ 0.8 (9B.4.4.2(b)(2)).')
        if not 0.2 - 1e-12 <= ac <= 2.0 + 1e-12:
            raise ValueError('The hole crack solutions cover 0.2 ≤ a/c ≤ 2.0 (9B.4.3.2(b)/9B.4.4.2(b)).')
        if not 0.5 - 1e-12 <= rh/t <= 2.0 + 1e-12:
            raise ValueError(f'Rh/t = {rh/t:.4g} is outside 0.5 ≤ Rh/t ≤ 2.0 (9B.4.3.2(b)/9B.4.4.2(b)).')
        if w is not None and not (rh + c)/w < 0.5:
            raise ValueError('The hole crack solutions require (Rh + c)/W < 0.5.')
        if kind == 'sc1' and sb != 0:
            raise ValueError('KPHSC1 is a membrane-stress solution (Eq. 9B.109); enter the bending stress only for the corner crack (KPHSC2).')
        q = q_factor(a, c)
        root = math.sqrt(math.pi*a/q)
        factor_one = one_crack_factor(a, c, t, rh) if spec.cracks == 'one' else 1.0            # 9B.120
        points = []
        for position, phi in (('deepest', math.pi/2), ('surface', 0.0)):
            if kind == 'sc1':
                f = sc1_mm(a, c, t, rh, w, phi, n)
                kp = f['mm']*(sm + pc)*root*factor_one                                         # 9B.109
                kr = f['mm']*residual*root*factor_one
                ks = f['mm']*secondary*root*factor_one
            else:
                f = sc2_factors(a, c, t, rh, w, phi, n)
                kp = (f['mm']*(sm + pc) + f['mb']*sb)*root*factor_one                          # 9B.121
                kr = f['mm']*residual*root*factor_one
                ks = f['mm']*secondary*root*factor_one
            points.append({'position': position, 'factors': f, 'kp': kp, 'k_residual': kr, 'k_secondary': ks,
                           'fad_length': a if position == 'deepest' else c})
        if spec.cracks == 'one':
            notes.append(f'One crack: the solution evaluated with n = 1 in fw (the instruction above Eq. 9B.117) times the Eq. 9B.120 factor {factor_one:.6f} (the clause note prints 9B.119; EDR-C75, EDR-C82).')
        else:
            notes.append('Two symmetric cracks (the solution baseline, 9B.4.3.2(c)/9B.4.4.2(c)).')
        if kind == 'sc2':
            notes.append('fw by Eq. 9B.117 (the clause prints 9B.116, which is the KPHSC1 g3; EDR-C75). Mb = Mm(μ per Eq. 9B.139)·H.')
    if any(pt['kp'] < 0 or pt['k_residual'] < 0 or pt['k_secondary'] < 0 for pt in points):
        raise ValueError('Negative primary, secondary or residual stress intensity at a crack-front point is outside the tensile interaction branch implemented here.')
    if through:
        reference = hole_reference(kind, None, c, t, sm, sb)
    else:
        reference = hole_reference(kind, spec.depth, c, t, sm, sb if kind == 'sc2' else 0.0)
    if reference['pm'] < 0:
        raise ValueError('Compressive primary membrane stress is outside the reference-stress branch implemented here.')
    ref = reference['sigma_ref']
    if not (math.isfinite(ref) and ref > 0):
        raise ValueError('The reference stress is not positive and finite for these inputs.')
    lr = ref/spec.yield_strength
    limit = fad_ordinate(lr) if lr <= spec.lr_max else None
    for pt in points:
        constraint = spec.tip_constraint if pt['position'] == 'surface' else spec.deepest_constraint
        divisor = 6 if constraint == 'plane_strain' else 2
        pt['constraint'] = constraint
        kp, ksr, flen = pt['kp'], pt['k_residual'] + pt['k_secondary'], pt['fad_length']
        eff = flen + (ksr/spec.yield_strength)**2/(divisor*math.pi)
        phi0 = math.sqrt(eff/flen)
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
        phi_f = phi0*xi if xi is not None else None
        kr = (kp + phi_f*ksr)*kf/spec.toughness if phi_f is not None else None
        pt.update(kp=kp*kf, k_residual=pt['k_residual']*kf, k_secondary=pt['k_secondary']*kf,
                  fad={'effective_length': eff, 'phi0': phi0, 'x': x, 'xi': xi, 'xi_source': source, 'missing': missing, 'phi': phi_f,
                       'kr': kr, 'kr_limit': limit, 'within_envelope': None if kr is None or limit is None else kr <= limit})
    krs = [pt['fad']['kr'] for pt in points]
    if lr > spec.lr_max or any(k is not None and limit is not None and k > limit for k in krs):
        status = 'outside_envelope'
    elif any(k is None for k in krs):
        status = 'incomplete'
    else:
        status = 'within_envelope'
    governing = max(points, key=lambda pt: pt['fad']['kr'] or 0)['position'] if status != 'incomplete' else None
    solution = {'tc1': 'KPHTC1 / RPHTC1', 'tc2': 'KPHTC2 / RPHTC2', 'sc1': 'KPHSC1 / RPHSC1', 'sc2': 'KPHSC2 / RPHSC2'}[kind]
    k_equation = {'tc1': '9B.97', 'tc2': '9B.103', 'sc1': '9B.109', 'sc2': '9B.121'}[kind]
    notes += ['A uniform residual (or secondary) stress, if entered, is applied through the membrane factor (EDR-C76).',
              'The stresses σm and σb are determined from strength-of-materials equations for the uncracked plate (9B.4.x.2); the workbench does not compute them.',
              'Applicability, load classification, toughness basis and engineering review are not established by this calculator.']
    return {'calculator_version': CALCULATOR_VERSION, 'solution': solution, 'kind': kind, 'cracks': spec.cracks, 'k_equation': k_equation,
            'limits': solution_limits(spec, through),
            'q': q, 'zeta': (c/rh if through else None), 'rh_over_t': rh/t,
            'a_over_t': (None if through else spec.depth/t), 'a_over_c': (None if through else spec.depth/c), 'points': points,
            'k_unit': 'MPa√m' if si else 'psi√in', 'stress_unit': 'MPa' if si else 'psi', 'length_unit': 'mm' if si else 'in',
            'reference_stress': reference, 'lr': lr, 'lr_max': spec.lr_max, 'fad_status': status, 'governing_point': governing,
            'disposition': 'not_evaluated', 'notes': notes, 'source_pdf_pages': [539, 540, 541, 542, 543, 544, 545, 753, 754, 755, 784, 785]}
