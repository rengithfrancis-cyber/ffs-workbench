"""Cracks at fillet welds: KFWSCE1/RFWSCE1, a semi-elliptical surface crack at the weld toe of a tee joint under through-wall
membrane and bending stress (9B.12.1 / 9C.12.1).

Sources (supplied 2021 PDF, equations read on the rendered pages): 9B.12.1 Eqs. 9B.250-9B.260 with Table 9B.22 (PDF 563-564, 748);
9C.12.1 (PDF 799) uses the 9C.3.4.1 reference stress with the equivalent membrane and bending stress; Figure 9B.33 (PDF 772).

K = (Mkm·Mm·(σm + pc) + Mkb·Mb·σb)·√(πa/Q) (Eq. 9B.250): Mm and Mb are the 9B.3.4.1 factors (Newman-Raju, with fw by Eq. 9B.19),
and the weld-toe magnification factors Mkm/Mkb come from Eqs. 9B.251-9B.260 with the Table 9B.22 parameters at the deepest point
(the source's point B) and the surface point (point A). Geometry (Figure 9B.33): rw is the weld-toe radius, α the weld angle and
L the attachment footprint length on the plate. Interpretations: register EDR-B18, EDR-C67 to EDR-C69.
A stateless calculator in consistent units (US in, psi, psi√in; SI mm, MPa, MPa√m).
"""
from functools import lru_cache
from types import SimpleNamespace
import hashlib
import json
import math
from pathlib import Path

from .circumferential import q_factor
from .fad import fad_ordinate
from .interaction_table import InteractionUnavailable, lookup_xi
from .plate import newman_raju, plate_reference, width_factor

CALCULATOR_VERSION = '1.2.0'   # 1.2.0 (0.98.11): the printed notes of 9B.12.1.2/9C.12.1.2 listed and the 9B.12.2/9C.12.1.3 general lists carried with every result
DATASET = ('table_9b_22_2021.json', '17c159003fa5c8ace480fdccc4b7aa733b39378d760693d5c66639b73af399c0')


@lru_cache(maxsize=1)
def _parameters():
    filename, expected = DATASET
    raw = (Path(__file__).parent/'data'/filename).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('Table 9B.22 dataset integrity check failed.')
    return json.loads(raw)['parameters']


def _limit(clause, condition, value, satisfied, note=''):
    return {'clause': clause, 'condition': condition, 'value': value, 'satisfied': bool(satisfied), 'note': note}


def solution_limits(spec):
    """The printed notes of 9B.12.1.2 and 9C.12.1.2 evaluated for the inputs (0.98.11)."""
    t, a, c = spec.thickness, spec.depth, spec.half_length
    rw, alpha, length = spec.weld_toe_radius, spec.weld_angle, spec.attachment_length
    return [_limit('9B.12.1.2(a)', 'component and crack geometry of Figure 9B.33', None, True, 'drawn with the result'),
            _limit('9B.12.1.2(b)(1)', '0 < a/t < 1.0 (evaluated for a/t ≤ 0.8 as the paired 9B.3.4.1 solution, EDR-C69)', a/t, 0 < a/t <= 0.8 + 1e-12),
            _limit('9B.12.1.2(b)(2)', '0 < a/c ≤ 1.0', a/c, 0 < a/c <= 1 + 1e-12),
            _limit('9B.12.1.2(b)(3)', '0.01 ≤ rw/t ≤ 0.07', rw/t, 0.01 - 1e-12 <= rw/t <= 0.07 + 1e-12),
            _limit('9B.12.1.2(b)(4)', 'π/6 ≤ α ≤ π/3', alpha, math.pi/6 - 1e-9 <= alpha <= math.pi/3 + 1e-9),
            _limit('9B.12.1.2(b)(5)', '0.16 ≤ L/t ≤ 4.0', length/t, 0.16 - 1e-12 <= length/t <= 4.0 + 1e-12),
            _limit('9B.12.1.2(c)', 'σm and σb from strength-of-materials equations for the uncracked section', (spec.membrane_stress, spec.bending_stress), True, 'entered by the engineer'),
            _limit('9C.12.1.1 / 9C.12.1.2(b)', 'the 9C.3.4.1 reference stress with the equivalent Pm and Pb per 9C.2.2.3; the weld-toe concentration is not applied to σref (EDR-C68)',
                   spec.restraint, True)]


GENERAL_SOLUTION = [   # 9B.12.2 / 9C.12.1.3: tee-junction fillet welds in pressurized components, the solutions the code lists for σ(x) of the uncracked junction
    {'junction': 'Flat plate tee junctions', 'solutions': ['KPTC', 'KPSCE3', 'KPECL', 'KPECE2'], 'implemented': ['KPTC', 'KPSCE3', 'KPECL', 'KPECE2']},
    {'junction': 'Longitudinal tee junctions in cylinders', 'solutions': ['KCTCL', 'KCSCLL3', 'KCSCLE3', 'KCECLL', 'KCECLE'], 'implemented': ['KCTCL', 'KCSCLL3', 'KCSCLE3', 'KCECLL', 'KCECLE']},
    {'junction': 'Circumferential tee junctions in cylinders', 'solutions': ['KCTCC1', 'KCTCC2', 'KCSCCL3', 'KCSCCE3', 'KCECCL', 'KCECCE'],
     'implemented': ['KCTCC1', 'KCTCC2', 'KCSCCL3', 'KCSCCE3', 'KCECCL', 'KCECCE']},
    {'junction': 'Circumferential tee junctions in spheres', 'solutions': ['KSTC', 'KSSCCL3', 'KSECCL', 'KSECCE'], 'implemented': ['KSTC', 'KSSCCL3', 'KSECCL', 'KSECCE']}]


def mk_factor(point, kind, a, c, t, rw, alpha, length):
    """Mkm or Mkb (Eqs. 9B.251-9B.260, Table 9B.22) at 'deepest' (source point B) or 'surface' (point A)."""
    p = [None] + _parameters()[f'{point}_{kind}']                                  # 1-based P1..P38
    ac, at, lt, sa = a/c, a/t, length/t, math.sin(alpha)
    g = p[2] + p[3]*ac                                                             # 9B.254
    h = p[4] + p[5]*ac                                                             # 9B.255
    f1 = (1.0 + p[1]*(rw/t)**g*sa**h*(1.0 - math.exp((p[6] + p[7]*ac)*lt)))*(1.0 + p[8]*ac**p[9])   # 9B.253
    f2 = f1*(1.0 - p[10] - p[11]*ac) - p[12] - p[13]*ac                            # 9B.256
    f3 = ((1.0 + p[14]*ac + p[15]*ac**2 + p[16]*ac**3 + p[17]*ac**4)
          * (p[18]*at + p[19]*at**2 + p[20]*at**3 + p[21]*at**4))                  # 9B.257
    if point == 'deepest':
        decay = at**p[24]
        f4 = (p[22]*math.exp(-p[23]*decay)
              + p[25]*ac*math.exp(-decay*(p[23] + p[26]*ac))
              + p[27]*lt*math.exp(-decay*(p[23] + p[28]*lt))
              + p[29]*(t/rw)*math.exp(-decay*(p[23] + p[30]*(t/rw)))
              + p[31]*sa*math.exp(-decay*(p[23] + p[32]*sa)))                      # 9B.258
        r = None
    else:
        r = (p[23] + p[24]*ac**p[25] + (p[26] + p[27]*ac**p[28])*lt
             + (p[29] + p[30]*ac**p[31])*(t/rw) + (p[32] + p[33]*ac**p[34])*sa)    # 9B.260
        f4 = math.exp(-r*at**p[22]) + (p[35] + p[36]*ac**p[37])*at**p[38]          # 9B.259
    mk = max((f1 - f2)*f4 + f2 + f3, 1.0)                                          # 9B.251 / 9B.252
    return {'f1': f1, 'f2': f2, 'f3': f3, 'f4': f4, 'g': g, 'h': h, 'r': r, 'mk': mk}


def fillet(spec):
    si = spec.unit_system == 'SI'
    kf = 1/math.sqrt(1000) if si else 1.0
    t, a, c, w = spec.thickness, spec.depth, spec.half_length, spec.half_width
    rw, alpha, length = spec.weld_toe_radius, spec.weld_angle, spec.attachment_length
    sm, sb, pc = spec.membrane_stress, spec.bending_stress, spec.crack_face_pressure
    if not 0 < a/t <= 0.8 + 1e-12:
        raise ValueError('The paired 9B.3.4.1 solution is evaluated for 0 < a/t ≤ 0.8 as in the plate tool (9B.12.1.2(b)(1) prints a/t < 1; EDR-C69).')
    if not 0 < a/c <= 1 + 1e-12:
        raise ValueError('KFWSCE1 requires 0 < a/c ≤ 1.0 (9B.12.1.2(b)(2)).')
    if not 0.01 - 1e-12 <= rw/t <= 0.07 + 1e-12:
        raise ValueError(f'rw/t = {rw/t:.4g} is outside 0.01 ≤ rw/t ≤ 0.07 (9B.12.1.2(b)(3)).')
    if not math.pi/6 - 1e-9 <= alpha <= math.pi/3 + 1e-9:
        raise ValueError('The weld angle must satisfy π/6 ≤ α ≤ π/3, i.e. 30° to 60° (9B.12.1.2(b)(4)).')
    if not 0.16 - 1e-12 <= length/t <= 4.0 + 1e-12:
        raise ValueError(f'L/t = {length/t:.4g} is outside 0.16 ≤ L/t ≤ 4.0 (9B.12.1.2(b)(5)).')
    fw = width_factor(c, a, t, w)
    q = q_factor(a, c)
    root = math.sqrt(math.pi*a/q)
    residual = spec.residual_stress                                                # equivalent membrane (uniform value from the tool)
    residual_b = getattr(spec, 'residual_bending', 0.0) or 0.0                     # equivalent bending of a through-thickness profile (EDR-C87)
    secondary = getattr(spec, 'secondary_stress', 0.0) or 0.0                      # engine use only (EDR-C67)
    secondary_b = getattr(spec, 'secondary_bending', 0.0) or 0.0
    points = []
    for position, phi in (('deepest', math.pi/2), ('surface', 0.0)):
        nr = newman_raju(a, c, t, phi, fw)
        mkm = mk_factor(position, 'mkm', a, c, t, rw, alpha, length)
        mkb = mk_factor(position, 'mkb', a, c, t, rw, alpha, length)
        kp = (mkm['mk']*nr['mm']*(sm + pc) + mkb['mk']*nr['mb']*sb)*root           # 9B.250
        kr = (mkm['mk']*nr['mm']*residual + mkb['mk']*nr['mb']*residual_b)*root     # residual through Mkm·Mm and Mkb·Mb (EDR-C67/C87)
        ks = (mkm['mk']*nr['mm']*secondary + mkb['mk']*nr['mb']*secondary_b)*root
        points.append({'position': position, 'mkm': mkm, 'mkb': mkb, 'mm': nr['mm'], 'mb': nr['mb'],
                       'kp': kp, 'k_residual': kr, 'k_secondary': ks, 'fad_length': a if position == 'deepest' else c})
    if any(pt['kp'] < 0 or pt['k_residual'] < 0 or pt['k_secondary'] < 0 for pt in points):
        raise ValueError('Negative primary, secondary or residual stress intensity at a crack-front point is outside the tensile interaction branch implemented here.')
    reference = plate_reference(SimpleNamespace(thickness=t, depth=a, half_length=c, half_width=w, restraint=spec.restraint,
                                                shape='semi_elliptical', loading='membrane_bending'), sm, sb)   # 9C.12.1.1 → 9C.3.4.1
    reference['branch'] = 'RFWSCE1 (RPSCE1 form, 9C.3.4.1)'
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
        phi_factor = phi0*xi if xi is not None else None
        kr = (kp + phi_factor*ksr)*kf/spec.toughness if phi_factor is not None else None
        pt.update(kp=kp*kf, k_residual=pt['k_residual']*kf, k_secondary=pt['k_secondary']*kf,
                  fad={'effective_length': eff, 'phi0': phi0, 'x': x, 'xi': xi, 'xi_source': source, 'missing': missing, 'phi': phi_factor,
                       'kr': kr, 'kr_limit': limit, 'within_envelope': None if kr is None or limit is None else kr <= limit})
    krs = [pt['fad']['kr'] for pt in points]
    if lr > spec.lr_max or any(k is not None and limit is not None and k > limit for k in krs):
        status = 'outside_envelope'
    elif any(k is None for k in krs):
        status = 'incomplete'
    else:
        status = 'within_envelope'
    governing = max(points, key=lambda pt: pt['fad']['kr'] or 0)['position'] if status != 'incomplete' else None
    notes = ['The weld-toe factors Mkm/Mkb (Eqs. 9B.251–9B.260, Table 9B.22) multiply the 9B.3.4.1 plate factors Mm/Mb; both are floored at 1.0 as printed.',
             'The source labels the deepest point B and the surface point A (Figure 9B.33).',
             ('Finite width: W is the half-width from the crack centre line (Figure 9B.33).' if w else 'Infinite plate width: fw = 1.'),
             'Reference stress: 9C.3.4.1 with the entered σm and σb (9C.12.1.1); the weld-toe concentration is a local K effect and is not applied to σref (EDR-C68).',
             'Crack-face pressure pc is added to σm in K only (Eq. 9B.250); it is not part of Pm for the reference stress.',
             ('A residual (or secondary) stress distribution is reduced to its equivalent membrane and bending stress (Eqs. 9B.4/9B.5, x from the '
              'weld toe) and applied through Mkm·Mm and Mkb·Mb, the same operators as the primary stress (EDR-C67/C87); a uniform value acts through Mkm·Mm.'),
             'The stresses σm and σb are determined from strength-of-materials equations for the uncracked section (9B.12.1.2(c)); the workbench does not compute them.',
             'Applicability, load classification, toughness basis and engineering review are not established by this calculator.']
    return {'calculator_version': CALCULATOR_VERSION, 'solution': 'KFWSCE1 / RFWSCE1', 'limits': solution_limits(spec), 'general_solution': GENERAL_SOLUTION, 'k_equation': '9B.250', 'q': q, 'fw': fw,
            'a_over_t': a/t, 'a_over_c': a/c, 'rw_over_t': rw/t, 'l_over_t': length/t, 'weld_angle': alpha,
            'c_over_w': (c/w if w else None), 'points': points,
            'k_unit': 'MPa√m' if si else 'psi√in', 'stress_unit': 'MPa' if si else 'psi', 'length_unit': 'mm' if si else 'in',
            'reference_stress': reference, 'lr': lr, 'lr_max': spec.lr_max, 'fad_status': status, 'governing_point': governing,
            'constraints': {'deepest': spec.deepest_constraint, 'surface': spec.tip_constraint},
            'disposition': 'not_evaluated', 'notes': notes, 'source_pdf_pages': [563, 564, 748, 772, 799]}
