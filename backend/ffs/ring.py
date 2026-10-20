"""Ring-stiffened cylinders: KRCSCCL1/RRCSCCL1 (360° circumferential surface crack at the toe of one fillet weld of an internal ring)
and KRCSCCL2/RRCSCCL2 (cracks at the toes of both fillet welds): internal ring under internal pressure, or the same solution
applied to an external ring under partial or full vacuum per 9B.9.1.2(f) (conservative; the entered pressure is then |dp| and
enters the stress intensity only — the reference stress takes the "otherwise" branch sigma_mc = 0 of Eq. 9C.83, EDR-C77).

Sources (supplied 2021 PDF, read on the rendered pages): 9B.9.1/9B.9.2 Eqs. 9B.226/9B.227 with Table 9B.21 (PDF 559-560, 741-747);
9C.9.1/9C.9.2 with Eqs. 9C.114/9C.115 and the RCSCCL2 reference stress of 9C.5.8.1, Eqs. 9C.77-9C.84 (PDF 789, 797); Figure 9B.28 (PDF 769).

K = p·Mp·√(πa) with Mp interpolated from Table 9B.21; the fillet-weld effect is included (9B.9.1.2(d)). The reference stress uses the
equivalent Pm and Pb of the axial surface stresses at the ring, σs,ID and σs,OD, from a stress analysis of the uncracked cylinder.
Interpretations: register EDR-B17, EDR-C63 to EDR-C65. A stateless calculator in consistent units (US in, psi, psi√in; SI mm, MPa, MPa√m).
"""
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path

from .circumferential import table_9b_11, u_360
from .fad import fad_ordinate
from .interaction_table import InteractionUnavailable, lookup_xi

CALCULATOR_VERSION = '1.4.0'   # 1.4.0 (0.98.11): the printed notes of 9B.9.1.2/9B.9.2.2 and 9C.9.1.2 listed with every result
DATASET = ('table_9b_21_2021.json', '6d02ef30ade8e9322e0dcce16ade4f1023c71460b979b6c669946a687521e5f1')


@lru_cache(maxsize=1)
def _dataset():
    filename, expected = DATASET
    raw = (Path(__file__).parent/'data'/filename).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('Table 9B.21 dataset integrity check failed.')
    data = json.loads(raw)
    data['index'] = {(n['ri_over_t'], n['ar_over_t'], n['a_over_t']): n for n in data['nodes']}
    return data


def _bracket(axis, value):
    for lo, hi in zip(axis, axis[1:]):
        if lo - 1e-9 <= value <= hi + 1e-9:
            if math.isclose(value, lo, rel_tol=1e-9, abs_tol=1e-12):
                return [(lo, 1.0)]
            if math.isclose(value, hi, rel_tol=1e-9, abs_tol=1e-12):
                return [(hi, 1.0)]
            w = (value - lo)/(hi - lo)
            return [(lo, 1 - w), (hi, w)]
    raise ValueError(f'{value:.6g} is outside the Table 9B.21 axis {axis[0]:g}–{axis[-1]:g}.')


def table_9b_21(ri_over_t, ar_over_t2, a_over_t):
    """Mp^1c and Mp^2c, trilinear in Ri/t (clamped to 10-300 per 9B.9.1.2(c)(3)), Ar/t² (1-32) and a/t (0.2-0.8)."""
    data = _dataset()
    if not 0.2 - 1e-9 <= a_over_t <= 0.8 + 1e-9:
        raise ValueError(f'a/t = {a_over_t:.4g} is outside 0.2 ≤ a/t ≤ 0.8 (9B.9.1.2(c)(1)).')
    if not 1.0 - 1e-9 <= ar_over_t2 <= 32.0 + 1e-9:
        raise ValueError(f'Ar/t² = {ar_over_t2:.4g} is outside 1 ≤ Ar/t ≤ 32 (9B.9.1.2(c)(2), read as Ar/t², EDR-C63).')
    ri_used = min(max(ri_over_t, 10.0), 300.0)
    corners = []
    m1 = m2 = 0.0
    for r, wr in _bracket(data['axes'][0], ri_used):
        for ar, wa in _bracket(data['axes'][1], ar_over_t2):
            for at, wt in _bracket(data['axes'][2], a_over_t):
                n = data['index'][(r, ar, at)]
                w = wr*wa*wt
                m1 += w*n['mp_1c']
                m2 += w*n['mp_2c']
                corners.append({'ri_over_t': r, 'ar_over_t': ar, 'a_over_t': at, 'weight': w, 'mp_1c': n['mp_1c'], 'mp_2c': n['mp_2c'], 'pdf_page': n['pdf_page']})
    return {'mp_1c': m1, 'mp_2c': m2, 'ri_over_t_used': ri_used, 'corners': corners, 'dataset_sha256': DATASET[1], 'interpolation': data['interpolation']}


def _limit(clause, condition, value, satisfied, note=''):
    return {'clause': clause, 'condition': condition, 'value': value, 'satisfied': bool(satisfied), 'note': note}


def solution_limits(spec, lookup, external, both):
    """The printed notes of 9B.9.1.2 (inherited by 9B.9.2.2(c)) and 9C.9.1.2 (inherited by 9C.9.2.2) evaluated for the inputs (0.98.11)."""
    ri, t, a = spec.inside_radius, spec.thickness, spec.depth
    at, rt, ar = a/t, ri/t, spec.ring_area/t**2
    return [_limit('9B.9.1.2(a)', 'component and crack geometry of Figure 9B.28', 'external ring' if external else 'internal ring', True, 'drawn with the result'),
            _limit('9B.9.1.2(b) / 9B.9.2.2(b)', 'Mp from Table 9B.21 (Mp²ᶜ for both toes, Mp¹ᶜ for one)', lookup['mp_2c'] if both else lookup['mp_1c'], True, 'trilinear interpolation'),
            _limit('9B.9.1.2(c)(1)', '0.2 ≤ a/t ≤ 0.8', at, 0.2 - 1e-9 <= at <= 0.8 + 1e-9),
            _limit('9B.9.1.2(c)(2)', '1.0 ≤ Ar/t ≤ 32.0, read as Ar/t² (EDR-C63)', ar, 1.0 - 1e-9 <= ar <= 32.0 + 1e-9),
            _limit('9B.9.1.2(c)(3)', '10 ≤ Ri/t ≤ 300; below 10 use 10, above 300 use 300', rt, True,
                   f"entered at Ri/t = {lookup['ri_over_t_used']:g}" if lookup['ri_over_t_used'] != rt else 'within range'),
            _limit('9B.9.1.2(d)', 'the fillet-weld effect is included in Mp; no magnification factor', None, True, 'applied'),
            _limit('9B.9.1.2(e)', 'W, T, L and I sections fillet-welded inside the vessel under positive internal pressure', None, not external, 'internal ring under pressure' if not external else 'not this configuration'),
            _limit('9B.9.1.2(f)', 'sections fillet-welded outside the vessel under partial or full vacuum (conservative)', None, True, 'applied per EDR-C77' if external else 'not this configuration'),
            _limit('9C.9.1.2(b)', 'Pm = (σs,ID + σs,OD)/2 and Pb = (σs,ID − σs,OD)/2 of the axial surface stresses at the ring (Eqs. 9C.114/9C.115)',
                   (spec.stress_id, spec.stress_od), True, 'from a stress analysis of the uncracked cylinder'),
            _limit('9C.9.1.1', 'the 9C.5.8.1 reference stress (Eqs. 9C.77–9C.84) with the equivalent Pm and Pb', 'RCSCCL2 form', True, 'σmc = 0 for the vacuum configuration (EDR-C77)' if external else '')]


def ring_reference(p, ri, t, a, s_id, s_od, external=False):
    """RRCSCCL1/2: Eqs. 9C.114/9C.115 for Pm and Pb, then the RCSCCL2 reference stress (Eqs. 9C.77-9C.84).
    σmc = pRi/t applies "with an internal pressure" (Eq. 9C.82) and is zero "otherwise" (Eq. 9C.83), so the
    external-vacuum configuration carries no hoop term; |Δp| enters only the stress intensity (EDR-C77)."""
    pm = (s_id + s_od)/2                                                                       # 9C.114
    pb = abs(s_id - s_od)/2                                                                    # 9C.115
    ro = ri + t
    sigma_mc = 0.0 if external else p*ri/t                                                     # 9C.83 / 9C.82
    alpha, tau = a/t, t/ro
    z = 1/(1 - alpha*((2 - 2*tau + alpha*tau)/(2 - tau)))                                      # 9C.79
    sig_m = math.sqrt(((sigma_mc - z*pm)**2 + sigma_mc**2 + (z*pm)**2)/2)                       # 9C.78
    u = u_360(alpha, ri/t)                                                                     # 9C.84 (Ri/t > 20 uses 20)
    ref = (pb + math.sqrt(pb**2 + 9*(u*sig_m*(1 - alpha)**2)**2))/(3*(1 - alpha)**2)            # 9C.77
    return {'equations': ['9C.114', '9C.115', '9C.77', '9C.78', '9C.79', '9C.83' if external else '9C.82', '9C.84'], 'pm': pm, 'pb': pb, 'sigma_mc': sigma_mc,
            'alpha': alpha, 'tau': tau, 'z': z, 'sigma_m_eq': sig_m, 'u': u, 'sigma_ref': ref}


def ring(spec):
    si = spec.unit_system == 'SI'
    kf = 1/math.sqrt(1000) if si else 1.0
    ri, t, a, p = spec.inside_radius, spec.thickness, spec.depth, spec.pressure
    external = getattr(spec, 'configuration', 'internal_pressure') == 'external_vacuum'
    if not 0 < a < t:
        raise ValueError('The crack depth must be positive and less than the shell thickness.')
    ar_over_t2 = spec.ring_area/t**2
    lookup = table_9b_21(ri/t, ar_over_t2, a/t)
    both = spec.cracks == 'both'
    mp = lookup['mp_2c'] if both else lookup['mp_1c']
    root = math.sqrt(math.pi*a)
    kp = p*mp*root                                                                             # 9B.226 / 9B.227
    g, g_lookup = table_9b_11('outside' if external else 'inside', t/ri, a/t)
    residual = list(getattr(spec, 'residual_profile', None) or [spec.residual_stress, 0.0, 0.0, 0.0, 0.0])
    secondary = list(getattr(spec, 'secondary_profile', None) or [getattr(spec, 'secondary_stress', 0.0) or 0.0, 0.0, 0.0, 0.0, 0.0])
    kr = sum(g[i]*residual[i]*(a/t)**i for i in range(5))*root                               # residual through G0–G4 of KCSCCL2 (EDR-C64/C88)
    ks = sum(g[i]*secondary[i]*(a/t)**i for i in range(5))*root                              # engine use only
    if p < 0:
        raise ValueError('Enter a non-negative pressure: the internal pressure (9B.9.1), or for the external ring under vacuum the '
                         'magnitude of the pressure differential (9B.9.1.2(f), EDR-C77).')
    if kp < 0 or kr < 0 or ks < 0:
        raise ValueError('Negative primary, secondary or residual stress intensity is outside the tensile interaction branch implemented here.')
    reference = ring_reference(p, ri, t, a, spec.stress_id, spec.stress_od, external)
    if reference['pm'] < 0:
        raise ValueError('Compressive primary membrane stress is outside the reference-stress branch implemented here.')
    ref = reference['sigma_ref']
    if not (math.isfinite(ref) and ref > 0):
        raise ValueError('The reference stress is not positive and finite for these inputs.')
    lr = ref/spec.yield_strength
    limit = fad_ordinate(lr) if lr <= spec.lr_max else None
    divisor = 6 if spec.constraint == 'plane_strain' else 2
    ksr = kr + ks
    eff = a + (ksr/spec.yield_strength)**2/(divisor*math.pi)
    phi0 = math.sqrt(eff/a)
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
    krat = (kp + phi*ksr)*kf/spec.toughness if phi is not None else None
    within = None if krat is None or limit is None else krat <= limit
    status = 'outside_envelope' if lr > spec.lr_max or within is False else 'incomplete' if krat is None else 'within_envelope'
    notes = []
    if lookup['ri_over_t_used'] != ri/t:
        notes.append(f"Ri/t = {ri/t:.4g} is outside 10–300; Table 9B.21 is entered at Ri/t = {lookup['ri_over_t_used']:g} (9B.9.1.2(c)(3)).")
    notes += ['The fillet-weld effect is included in Mp; no magnification factor is applied (9B.9.1.2(d)).',
              ('External ring under partial or full vacuum (Figure 9B.28(b)): the internal-ring stress-intensity solution is applied per 9B.9.1.2(f) '
               'with p = |Δp|. The source states the result is conservative because the shell membrane stress is compressive; the only tensile stress '
               'is the local through-wall bending at the attachment. The reference stress takes σmc = 0 per Eq. 9C.83 — the pRi/t hoop term applies '
               'only with internal pressure (Eq. 9C.82) — so |Δp| enters the stress intensity only (EDR-C77).') if external else
              'Internal ring under internal pressure (Figure 9B.28(a)); the crack-face pressure is part of the published Mp.',
              'σs,ID and σs,OD are the axial surface stresses at the ring from a stress analysis of the uncracked cylinder (9C.9.1.2(b)).',
              f'Ar/t is read as the dimensionless Ar/t² = {ar_over_t2:.4g} (EDR-C63).',
              f'A residual (or secondary) stress distribution Σ σi (x/t)^i, x from the cracked surface, enters through G0–G4 of the 360° circumferential crack (Table 9B.11, {"outside" if external else "inside"} surface); a uniform value uses G0 only (EDR-C64/EDR-C77/EDR-C88).',
              'Applicability, load classification, toughness basis and engineering review are not established by this calculator.']
    point = {'position': 'deepest', 'mp': mp, 'g0_residual': g[0], 'g_residual': list(g), 'residual_profile': residual, 'secondary_profile': secondary, 'kp': kp*kf, 'k_residual': kr*kf, 'k_secondary': ks*kf, 'constraint': spec.constraint,
             'fad': {'effective_length': eff, 'phi0': phi0, 'x': x, 'xi': xi, 'xi_source': source, 'missing': missing, 'phi': phi, 'kr': krat,
                     'kr_limit': limit, 'within_envelope': within}}
    return {'calculator_version': CALCULATOR_VERSION, 'solution': 'KRCSCCL2 / RRCSCCL2' if both else 'KRCSCCL1 / RRCSCCL1', 'limits': solution_limits(spec, lookup, external, both), 'cracks': spec.cracks,
            'configuration': 'external_vacuum' if external else 'internal_pressure',
            'k_equation': '9B.227' if both else '9B.226', 'ri_over_t': ri/t, 'ar_over_t2': ar_over_t2, 'a_over_t': a/t, 'points': [point],
            'table_lookup': {k: v for k, v in lookup.items()}, 'residual_lookup': g_lookup,
            'k_unit': 'MPa√m' if si else 'psi√in', 'stress_unit': 'MPa' if si else 'psi', 'length_unit': 'mm' if si else 'in',
            'reference_stress': reference, 'lr': lr, 'lr_max': spec.lr_max, 'fad_status': status, 'governing_point': 'deepest' if krat is not None else None,
            'disposition': 'not_evaluated', 'notes': notes, 'source_pdf_pages': [559, 560, 741, 742, 743, 744, 745, 746, 747, 769, 789, 797]}
