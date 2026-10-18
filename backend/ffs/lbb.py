"""Leak-before-break numerical steps for a longitudinal or circumferential crack in a cylinder (9.5.2; PDF 477–479).

STEP 2 (critical through-wall length) uses the through-wall calculators (KCTCL/RCTCL, KCTCC1/2 / RCTCC1/2), the LBB flaw
follows Eq. 9.21 (2c_LBB = 2c + 2t), and STEP 3 (leak area) uses the Annex 9E.2.1/9E.2.2 COA with the 9E.2.4 plasticity
correction at the through-wall Lr. STEP 1 (initial flaw), the leak-rate calculation and detectability (STEP 4,
9.5.2.6, Annex 9A references) and the 9.5.2.2 limitations are not evaluated; an optional comparison with a
user-supplied detectable leak area is offered. The disposition stays not_evaluated.
"""
from copy import copy
import math
from types import SimpleNamespace

from .coa import crack_opening_area
from .through_wall import lambda_limit, through_wall

LBB_VERSION = '1.1.0'
SCAN_POINTS = 240
LIMITATIONS = [
    '9.5.2.2(a): the leak is readily detectable (insulation, tight cracks and the contained fluid considered).',
    '9.5.2.2(b): the flaw is not near stress concentrations or high residual stress that could promote surface growth '
    '(not for non-PWHT circumferential welds unless justified).',
    '9.5.2.2(c): the crack growth rate is not potentially high, so there is time to detect the leak and act (especially under pneumatic pressure).',
    '9.5.2.2(d): the consequences of a leak are acceptable (hazardous, low-boiling or auto-ignition fluids; pneumatic or autorefrigeration effects).',
]


def _tw(spec, c):
    s = copy(spec)
    s.half_length = c
    return through_wall(s)


def critical_half_length(spec):
    """Smallest through-wall half-length at which the FAD point at either surface leaves the envelope (scan, then bisection)."""
    ri, t = spec.inside_radius, spec.thickness
    limit = lambda_limit(t/ri, spec.orientation)
    c_max = limit*math.sqrt(ri*t)/1.818*(1 - 1e-12)
    if spec.orientation == 'circumferential':
        c_max = min(c_max, math.pi*(ri + t/2)*(1 - 1e-9))
    c_min = 1e-3*math.sqrt(ri*t)
    previous = None
    for k in range(SCAN_POINTS + 1):
        c = c_min*(c_max/c_min)**(k/SCAN_POINTS)                 # geometric scan in c
        status = _tw(spec, c)['fad_status']
        if status == 'incomplete':
            return {'status': 'incomplete', 'half_length': None, 'c_max': c_max,
                    'note': f'The FAD point is incomplete at c = {c:.6g} (Table 9.3 interaction not available).'}
        if status == 'outside_envelope':
            if previous is None:
                return {'status': 'below_scan', 'half_length': None, 'c_max': c_max,
                        'note': f'Already outside the envelope at the smallest scanned c = {c:.6g}: no through-wall length is acceptable.'}
            low, high = previous, c
            for _ in range(80):
                mid = (low + high)/2
                if _tw(spec, mid)['fad_status'] == 'outside_envelope':
                    high = mid
                else:
                    low = mid
                if high - low <= 1e-9*high:
                    break
            return {'status': 'determined', 'half_length': low, 'c_max': c_max,
                    'note': 'Largest scanned through-wall half-length with the FAD point inside the envelope at both surfaces '
                            '(geometric scan of %d points, then bisection to relative 1e-9).' % SCAN_POINTS}
        previous = c
    return {'status': 'beyond_limit', 'half_length': None, 'c_max': c_max,
            'note': f'The FAD point stays inside the envelope up to the implemented length limit (λ ≤ {limit:g} or half the circumference; c = {c_max:.6g}); '
                    'the critical length is longer than the implemented range.'}


def leak_area(spec, c, lr):
    """Annex 9E.2.1/9E.2.2 COA for the primary loading at half-length c; the smaller surface value is the leak area.

    For a circumferential crack under pressure, a net-section axial force enters the COA as membrane stress F/(π(Ro² − Ri²)).
    """
    pressure_mode = spec.loading == 'pressure'
    plastic = spec.use_plasticity and lr <= 1.2
    ri, ro = spec.inside_radius, spec.inside_radius + spec.thickness
    axial = spec.axial_force/(math.pi*(ro**2 - ri**2)) if spec.orientation == 'circumferential' else 0.0
    coa_spec = SimpleNamespace(unit_system=spec.unit_system, orientation=spec.orientation, inside_radius=spec.inside_radius,
                               thickness=spec.thickness, half_length=c, modulus=spec.modulus, moment=spec.moment,
                               pressure=spec.pressure if pressure_mode else 0.0,
                               membrane=axial if pressure_mode else spec.membrane_stress,
                               bending=0.0 if pressure_mode else spec.bending_stress,
                               load_ratio=lr if plastic else None,
                               load_ratio_source=('Through-wall Lr from the KCTCL/RCTCL calculation at this length.' if plastic else ''))
    result = crack_opening_area(coa_spec, spec.unit_system)
    key = 'coa' if plastic else 'coa_elastic'
    areas = {s: v[key] for s, v in result['surfaces'].items()}
    return {'half_length': c, 'surfaces': areas, 'leak_area': min(areas.values()), 'basis': key,
            'plasticity_applied': plastic, 'plasticity_note': (None if plastic or not spec.use_plasticity else
                                                               f'Lr = {lr:.4g} > 1.2: Eq. 9E.32 is not valid; elastic COA reported.'),
            'closed': any(v['closed'] for v in result['surfaces'].values()), 'coa': result}


def lbb(spec):
    t = spec.thickness
    c_lbb = spec.flaw_half_length + t                                         # Eq. 9.21
    postulated = _tw(spec, c_lbb)
    critical = critical_half_length(spec)
    steps = {'step_1': {'status': 'not_evaluated',
                        'note': 'Show with the main assessment (9.4.3/9.4.4) that the largest initial flaw does not lead to fracture for all load cases.'}}
    steps['step_2'] = {'status': critical['status'], 'critical_half_length': critical['half_length'], 'c_max': critical['c_max'],
                       'note': critical['note'], 'all_load_cases': 'Only the entered load case is evaluated; repeat for every applicable load case.'}
    lbb_flaw = {'half_length': c_lbb, 'equation': '9.21', 'fad_status': postulated['fad_status'], 'lr': postulated['lr'],
                'kr': {p['surface']: p['fad']['kr'] for p in postulated['points']},
                'acceptable': postulated['fad_status'] == 'within_envelope'}
    leak_lbb = leak_area(spec, c_lbb, postulated['lr'])
    leak_critical = None
    if critical['half_length'] is not None:
        at_critical = _tw(spec, critical['half_length'])
        leak_critical = leak_area(spec, critical['half_length'], at_critical['lr'])
        leak_critical['lr'] = at_critical['lr']
    steps['step_3'] = {'status': 'calculated' if leak_critical else 'not_determined',
                       'note': 'Leak area = the smaller of the inside and outside COA (Annex 9E.2.1 longitudinal, 9E.2.2 circumferential) '
                               'for the primary loading.'}
    comparison = None
    if spec.detectable_area is not None and leak_critical is not None:
        comparison = {'detectable_area': spec.detectable_area, 'source': spec.detectable_area_source,
                      'leak_area_at_critical_length': leak_critical['leak_area'],
                      'criterion': 'numerically_met' if leak_critical['leak_area'] >= spec.detectable_area else 'not_met'}
    steps['step_4'] = {'status': 'not_evaluated', 'comparison': comparison,
                       'note': 'Leak-rate calculation (9.5.2.6; Annex 9A references [18], [32]) is not implemented. The optional comparison '
                               'uses a user-supplied leak area that the detection system can detect; its basis is the user\'s.'}
    margin = (critical['half_length']/c_lbb) if critical['half_length'] else None
    length = 'mm' if spec.unit_system == 'SI' else 'in'
    return {'lbb_version': LBB_VERSION, 'orientation': spec.orientation, 'length_unit': length, 'area_unit': length+'²',
            'existing_flaw': {'half_length': spec.flaw_half_length, 'depth': spec.flaw_depth},
            'lbb_flaw': lbb_flaw, 'critical_length_ratio': margin, 'steps': steps,
            'leak_area_lbb_flaw': leak_lbb, 'leak_area_critical': leak_critical,
            'through_wall_lbb_flaw': postulated,
            'limitations_not_evaluated': LIMITATIONS,
            'disposition': 'not_evaluated',
            'notes': ['Eq. 9.21 (2c_LBB = 2c + 2t) applies to surface and buried flaws and is more restrictive than the 9.3.6.6 recategorization (9.5.2.4).',
                      ('Critical length and LBB flaw use the KCTCC1/2 / RCTCC1/2 circumferential through-wall solutions (9B.5.2/9B.5.3, 9C.5.2/9C.5.3) '
                       'with their per-row λ project limits.' if spec.orientation == 'circumferential' else
                       'Critical length and LBB flaw use the KCTCL/RCTCL through-wall solution (9B.5.1/9C.5.1) with its λ ≤ 9 project limit.'),
                      'COA uses the primary loading only; residual-stress crack-face rotation (9E.1.2.4) is not included.',
                      'A leak-before-break case also needs STEP 1, leak-rate and detectability evidence, every load case and the 9.5.2.2 limitations.'],
            'source_pdf_pages': [477, 478, 479]}
