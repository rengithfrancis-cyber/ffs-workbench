"""Explicit inside-pressure Eq. 9B.187 with its paired reference stress.

Source: supplied 2021 PDF 550. This is the printed fourth-order expression,
not an exact integration of the Lamé distribution or a full FFS assessment.
Reference stress: 9C.85 shell branch for t/Ri < 1; Eq. 9C.124 / Table 9C.2
heavy-wall branch for 1 ≤ t/Ri ≤ 3 (PDF 799–810).
"""
import math

from .heavy_wall import HEAVY_WALL_MIN, lookup_f_ref
from .source_registry import GOVERNING_SOURCE


FULL_PRESSURE = 'equation_9b_187'


def validate_pressure_selection(request, example, values):
    if request.pressure_sif != FULL_PRESSURE:
        return
    if example['method'] != 'KCSCLE1' or (example['surface'] != 'inside' and not example.get('generic')):
        raise ValueError('Eq. 9B.187 requires the inside-surface KCSCLE1 pressure solution. '
                         'Polynomial and outside report templates cannot select this pressure mode.')
    outside = example['surface'] == 'outside'          # 0.99.5: the outside family takes the full printed Eq. 9B.188 under the same selection
    if request.pressure_reference == 'neglect_small_bending':
        raise ValueError(f"Eq. {'9B.188' if outside else '9B.187'} mode requires pressure bending Pb = {'-p/2 under 9C.50' if outside else 'p/2 under 9C.49'}; "
                         'select automatic or include_bending reference stress.')
    if heavy_wall(values):
        # Table 9C.2 must cover the geometry before any calculation is attempted.
        lookup_f_ref(geometry(values), example['surface'])


def heavy_wall(values):
    return values['thickness']/values['inside_radius'] >= HEAVY_WALL_MIN


def geometry(values):
    return {'t_over_ri': values['thickness']/values['inside_radius'],
            'a_over_c': values['depth']/values['half_length'],
            'a_over_t': values['depth']/values['thickness']}


def equation_9b_187(pressure, radius, thickness, depth, q, gi):
    ratio = depth/radius
    # Crack-face pressure is already in the 2*G0 term. Do not add p again.
    terms = [2*gi[0], -2*gi[1]*ratio, 3*gi[2]*ratio**2,
             -4*gi[3]*ratio**3, 5*gi[4]*ratio**4]
    # Ro^2-Ri^2 = t*(2*Ri+t); factored form avoids thin-wall cancellation.
    multiplier = pressure*(radius+thickness)**2/(thickness*(2*radius+thickness))
    bracket = math.fsum(terms)
    value = multiplier*bracket*math.sqrt(math.pi*depth/q)
    if not all(math.isfinite(v) for v in [*terms, multiplier, bracket, value]):
        raise ValueError('Pressure solution exceeds the supported numerical range.')
    if value < 0:
        raise ValueError('Eq. 9B.187 gives negative crack driving force for these inputs/coefficient rows; '
                         'the selected tensile interaction branch cannot evaluate it.')
    return value, {'a_over_ri': ratio, 'terms': terms, 'bracket': bracket}


def source_evidence(heavy=False, surface='inside'):
    outside = surface == 'outside'
    common = {'equation': '9B.188' if outside else '9B.187', 'pdf_page': 550, 'printed_page': '9B-26', 'source': dict(GOVERNING_SOURCE)}
    if heavy:
        return {**common, 'reference_branch': 'heavy_wall_9c14',
                'reference_equations': ['9C.124', 'Table 9C.2'],
                'reference_pdf_pages': [799, 800, 806, 807, 808, 809, 810],
                'branch': ('Outside pressure, heavy wall; Eq. 9C.124 σref = F_ref·p with Table 9C.2 (external crack). No crack-face pressure.' if outside else
                           'Inside pressure, heavy wall; Eq. 9C.124 σref = F_ref·p with Table 9C.2 (internal crack). '
                           'F_ref includes crack-face pressure.'),
                'scope': 'Base and edge only; 1 ≤ t/Ri ≤ 3, 0.2 ≤ a/t ≤ 0.8, 0.03125 ≤ a/c ≤ 2 (Table 9C.2 nodes; no node below 0.03125, so a long crack in a heavy wall is refused). '
                         'Trilinear interpolation of F_ref is a project choice pending approval; general crack-front '
                         'positions and complete eligibility remain open.'}
    return {**common, 'reference_branch': 'shell_9c85',
            'reference_equations': ['9C.48', '9C.50' if outside else '9C.49', '9C.8', '9C.18', '9C.19', '9C.32', '9C.85', '9C.86'],
            'reference_pdf_pages': [776, 777, 778, 782, 785, 790],
            'branch': f"{'Outside' if outside else 'Inside'} pressure; Eq. 9C.85 with recommended net-section rectangular-area Ms (9C.18)"
                      + (' and Pb = -p/2 (9C.50).' if outside else '.'),
            'scope': 'Base and edge only; 0 < a/t ≤ 0.8, 0 < a/c ≤ 2 (Q by Eq. 9B.16 above 1; the 9B.5.10.2(e) long-crack blend of G0/G1 below 0.03125), 0 < t/Ri < 1. '
                     'For 1 ≤ t/Ri ≤ 3 the heavy-wall Eq. 9C.124 branch is used instead. '
                     'General crack-front positions and complete eligibility remain open.'}
