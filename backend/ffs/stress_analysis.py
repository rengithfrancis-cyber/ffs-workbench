"""Annex 9B.1–9B.2 and 9C.1–9C.2: stress analysis for crack-like flaw assessment (0.98.4; PDF 525–528, 773–780, 817).

Stress distributions (9B.2.2 / 9C.2.2):
  Eqs. 9B.1/9B.2 (= 9C.1/9C.2)  statically equivalent membrane and bending stresses of a general through-wall distribution,
                                by trapezoidal integration of the entered points (x from the cracked surface, 0 ≤ x ≤ t);
  Eq. 9B.3 (= 9C.3)             the fourth-order polynomial, fitted to the points by backend/ffs/primary_profile.py (EDR-E12);
  Eqs. 9B.4/9B.5 (= 9C.4/9C.5)  the equivalent membrane and bending stresses of the polynomial (closed form; the exact
                                integrals of Eqs. 9B.1/9B.2 of the polynomial give the same coefficients);
  Eq. 9B.6 (= 9C.6)             the polynomial with a net-section (global) bending stress for a circumferential crack;
  Eq. 9B.7                      bending from weld misalignment or out-of-roundness, σb = σm·Rb (Rb from Part 8).

Surface correction (bulging) factors (9B.2.3 / 9C.2.3):
  Eq. 9C.7 λ; cylinder longitudinal Mt by Eq. 9C.8 (recommended), 9C.9/9C.10 (approximate) and 9C.11 (upper bound);
  Eqs. 9C.12/9C.13 Mt = G0 or Gp from the Annex 9B through-wall tables; cylinder circumferential Eq. 9C.14; sphere
  Eqs. 9C.15 (recommended) and 9C.16 (approximate); surface cracks: Ms^L (Eq. 9C.17, factor C), Ms^NS (Eq. 9C.18 with λa of
  Eq. 9C.19; Eq. 9C.20 equivalent-ellipse; Eq. 9C.21 areas); the 9C.22/9C.23 choice (net section recommended).

Load ratio and collapse (9C.2.4 / 9C.2.5): Eqs. 9C.24–9C.26; the Figure 9C.1 failure regions (zone boundaries read from
the figure, EDR-C106); the collapse type of each reference-stress solution per 9C.2.5.2(a) (EDR-C107); the structural
cut-off from a gross-collapse load (9C.2.5.4(b)).

Every function is stateless and unit-agnostic (consistent units). Nothing here evaluates acceptance.
"""
import hashlib
import json
import math
from functools import lru_cache
from pathlib import Path

from .fad import fad_ordinate
from .primary_profile import from_points
from .sphere import kstc_influence, mt_sphere
from .through_wall import folias_mt, influence

STRESS_ANALYSIS_VERSION = '1.0.0'
TABLE_9B_1 = ('table_9b_1_2021.json', '4d1ded7ad7f8b0ba5cea5e13f19deae99649d86caaa85963a331aa25f6ba68a3')
ZONE_1_CROSSING = 0.32   # Figure 9C.1: the Zone 1/Zone 2 ray from the origin crosses the FAD curve at Lr ≈ 0.32 (read from the figure)
LOCAL_C_DEFAULT = 0.85   # 9C.2.3.3(a): C = 1.0 rectangular, 0.67 parabolic, 0.85 optimum fit (references [7], [8])

GUIDANCE = {
    '9B.1.1': 'Annex 9B gives stress intensity factor solutions for crack geometries likely in pressurized components, used in the Part 9 assessment.',
    '9B.1.2': 'Table 9B.1 summarises the solutions; they are recommended for most applications for accuracy, range and convenience, and are not exhaustive.',
    '9B.1.3': 'Plate solutions may approximate a curved shell through a surface correction (bulging) factor (9B.2.3) only when no shell solution is listed.',
    '9B.1.4': 'Each solution has an identifier (component, crack geometry, loading) whose reference-stress pair is the same identifier with R in place of K.',
    '9B.1.5': 'Solutions not in the Annex may come from handbooks or the cited compilations when geometry and loading correspond; otherwise from a numerical method.',
    '9B.2.1.1': 'A stress analysis (handbook or numerical) gives the stress normal to the crack face; the distribution may be linear or highly non-linear.',
    '9B.2.1.2': 'The distribution normal to the crack face is determined for the primary, secondary and residual loading conditions on the uncracked geometry.',
    '9B.2.1.3': 'Each operating condition is a separate assessment with its own stress distribution (the product\'s load cases).',
    '9B.2.2.1': 'The solutions take the coefficients of a linear or fourth-order polynomial distribution, or a general distribution with a weight function.',
    '9B.2.2.2': 'A general distribution comes from an elasticity solution (for example Lamé) or a numerical analysis; it may be highly non-linear.',
    '9B.2.2.5': 'Membrane and bending distributions are linear through the wall; plate and shell finite elements give them directly.',
    '9B.2.3.1': 'Surface correction (bulging) factors quantify the local stress increase at a crack in a shell, applied to the membrane part.',
    '9B.2.3.2': 'Through-wall factors are defined in 9C.2.3.2; surface-crack factors follow 9C.2.3.3, with the net-section form recommended.',
    '9C.1.1': 'Annex 9C gives the reference stress solutions used with the Annex 9B stress intensity factors in the Part 9 FAD assessment.',
    '9C.1.2': 'Some stress-analysis concepts follow ASME VIII-2 Part 5 (an external dependency of the inventory).',
    '9C.1.3': 'The reference stress solutions are summarised in Table 9B.1 with their stress intensity factor pairs.',
    '9C.1.4': 'Plate reference stress solutions approximate cylinders and spheres through the surface correction factor; experiments support it.',
    '9C.1.5': 'The reference stress identifier pairs with the stress intensity factor identifier (for example RPTC with KPTC).',
    '9C.1.6': 'Reference stress solutions not in the Annex may come from the cited publications or a numerical (limit-load) analysis.',
    '9C.2.1.1': 'A stress analysis gives the stress normal to the crack face; the distribution may be linear or highly non-linear.',
    '9C.2.1.2': 'Primary-load distributions follow the service conditions on the uncracked geometry; each operating condition is assessed separately.',
    '9C.2.1.3': 'P replaces σ to mark the stresses used for the reference stress and Lr as primary stress (VIII-2 Part 5 categories).',
    '9C.2.2.1': 'The reference stress solutions take the membrane and bending coefficients of a linear distribution.',
    '9C.2.2.2': 'Statically equivalent membrane and bending stresses follow from the general distribution by Eqs. 9C.1/9C.2 (unit width).',
    '9C.2.2.5': 'Membrane and bending distributions are used directly in the reference stress solutions.',
    '9C.2.3.1': 'The Folias (bulging) factor magnifies the membrane stress of a plate-type reference stress to represent the shell.',
    '9C.2.4.2': 'A reference stress solution converts to a yield load by Eq. 9C.26; a limit load follows by using the flow stress (Annex 2E).',
    '9C.2.5.1': 'The FAD point locates the failure mode: Zone 1 fracture (elastic) controlled, Zone 2 elastic-plastic fracture, Zone 3 collapse controlled; '
                '1 − Kr on the failure line is the plasticity enhancement of the driving force.',
    '9C.2.5.3': 'The reference stress solutions are for a single flaw; interacting flaws are recategorized (Part 9) and non-interacting flaws may still '
                'affect collapse, for which allowance should be made.',
    '9C.2.5.4': 'A gross-collapse assessment is recommended so that the local stresses do not fail the structure elsewhere; the ratio of the gross '
                'collapse load away from the crack to the local or net-section collapse load at the crack is a cut-off on Lr (may be below 1).',
}

# 9C.2.5.2(a): collapse type of each reference-stress solution in this product (author's reading, EDR-C107).
COLLAPSE_TYPES = {
    **{code: ('local', 'plate ligament solution (9C.3)') for code in ('RPTC', 'RPSCL1', 'RPSCL2', 'RPSCE1', 'RPSCE2', 'RPSCE3', 'RPECL', 'RPECE1', 'RPECE2')},
    **{code: ('local', 'plate-with-hole ligament solution (9C.4)') for code in ('RPHTC1', 'RPHTC2', 'RPHSC1', 'RPHSC2')},
    **{code: ('net_section', 'through-wall shell solution: the plate form with the bulging factor Mt, no remaining ligament')
       for code in ('RCTCL', 'RCTCC1', 'RCTCC2', 'RSTC')},
    **{code: ('net_section', 'cylinder or sphere solution that does not use the plate ligament formulas (net-section collapse of the cracked section)')
       for code in ('RCSCLL1', 'RCSCLL2', 'RCSCLL3', 'RCSCCL1', 'RCSCCL2', 'RCSCCL3', 'RSSCCL1', 'RSSCCL2', 'RSSCCL3', 'RRCSCCL1', 'RRCSCCL2')},
    **{code: ('depends_on_ms', 'plate ligament formula with the surface correction Ms: local collapse with Ms^L (9C.17), net-section collapse with Ms^NS (9C.18)')
       for code in ('RCSCLE1', 'RCSCLE2', 'RCSCLE3', 'RCSCCE1', 'RCSCCE2', 'RCSCCE3', 'RSSCCE1', 'RSSCCE2', 'RSSCCE3',
                    'RCECLL', 'RCECCL', 'RCECLE', 'RCECCE', 'RSECCL', 'RSECCE')},
    **{code: ('net_section', 'bars and bolts (9C.11) are net-section collapse solutions') for code in ('RBSCL', 'RBSCS', 'RBSCC', 'RBSC')},
    **{code: ('local', 'nozzle corner crack: plate-type ligament form (9C.8) with the local stress') for code in ('RNCC1', 'RNCC2')},
    'RFWSCE1': ('local', 'fillet-weld toe crack: the plate semi-elliptical ligament solution 9C.3.4 (9C.12.1)'),
}


# ---------------------------------------------------------------------------------------------------------------------
# Stress distributions
# ---------------------------------------------------------------------------------------------------------------------
def membrane_bending_from_points(points, thickness):
    """Eqs. 9B.1/9B.2 (9C.1/9C.2): σm = (1/t)∫σ dx and σb = (6/t²)∫σ(t/2 − x) dx by the trapezoidal rule over the entered points.

    x is the distance from the cracked surface; the points must span the wall (first at x = 0, last at x = t, within 1e-9·t).
    """
    t = thickness
    pts = sorted((float(x), float(s)) for x, s in points)
    if len(pts) < 2:
        raise ValueError('At least two through-wall stress points are needed for the Eq. 9B.1/9B.2 integration.')
    if not all(math.isfinite(x) and math.isfinite(s) for x, s in pts):
        raise ValueError('Stress points must be finite numbers.')
    if abs(pts[0][0]) > 1e-9*t or abs(pts[-1][0] - t) > 1e-9*t:
        raise ValueError('The points must span the wall: the first at x = 0 (cracked surface) and the last at x = t.')
    if any(x1 <= x0 for (x0, _), (x1, _) in zip(pts, pts[1:])):
        raise ValueError('Through-wall positions must be distinct.')
    # σ is piecewise linear between the entered points; ∫σ dx is the trapezoidal rule and ∫σ(t/2 − x) dx, a quadratic on each
    # segment, is integrated exactly (product of two linear functions), so a linear profile reproduces Eqs. 9B.4/9B.5 exactly.
    membrane = bending = 0.0
    for (x0, s0), (x1, s1) in zip(pts, pts[1:]):
        h = x1 - x0
        membrane += h*(s0 + s1)/2
        w0, w1 = t/2 - x0, t/2 - x1
        bending += h*(s0*w0 + (s0*(w1 - w0) + w0*(s1 - s0))/2 + (s1 - s0)*(w1 - w0)/3)
    return {'membrane': membrane/t, 'bending': 6*bending/t**2, 'points': len(pts), 'equations': ['9B.1', '9B.2'],
            'method': 'piecewise-linear σ(x) between the entered points, integrated exactly (unit width)'}


def polynomial_value(coefficients, x_over_t):
    """Eq. 9B.3 (9C.3): σ(x) = Σ σi (x/t)^i."""
    return sum(c*x_over_t**i for i, c in enumerate(coefficients))


def equivalent_membrane_bending(coefficients):
    """Eqs. 9B.4/9B.5 (9C.4/9C.5): σm = σ0 + σ1/2 + σ2/3 + σ3/4 + σ4/5; σb = −σ1/2 − σ2/2 − 9σ3/20 − 6σ4/15."""
    s0, s1, s2, s3, s4 = (list(coefficients) + [0.0]*5)[:5]
    return s0 + s1/2 + s2/3 + s3/4 + s4/5, -(s1/2 + s2/2 + 9*s3/20 + 6*s4/15)


def polynomial_integrals(coefficients):
    """Eqs. 9B.1/9B.2 applied analytically to the polynomial: Σ σi/(i+1) and 6·Σ σi (1/(2(i+1)) − 1/(i+2)); equal to Eqs. 9B.4/9B.5."""
    membrane = sum(c/(i + 1) for i, c in enumerate(coefficients))
    bending = 6*sum(c*(1/(2*(i + 1)) - 1/(i + 2)) for i, c in enumerate(coefficients))
    return membrane, bending


def net_section_distribution(coefficients, sigma5, sigma6, x_over_t, xg, yg, inside_radius, thickness):
    """Eq. 9B.6 (9C.6): the fourth-order polynomial plus the net-section bending terms σ5·yg/(Ri + t) + σ6·xg/(Ri + t)."""
    ro = inside_radius + thickness
    return polynomial_value(coefficients, x_over_t) + sigma5*yg/ro + sigma6*xg/ro


def misalignment_bending(membrane, rb):
    """Eq. 9B.7: σb = σm·Rb for weld misalignment or shell out-of-roundness (Rb from Part 8)."""
    return membrane*rb


def stress_profile(spec):
    """The 9B.2.2 stress distribution block of a stress-analysis request."""
    t = spec.thickness
    out = {'thickness': t, 'kind': spec.kind, 'equations': [], 'notes': []}
    if spec.kind == 'points':
        points = [list(p) for p in spec.points]
        integrated = membrane_bending_from_points(points, t)
        out.update(integrated=integrated)
        out['equations'] += integrated['equations']
        out['membrane'], out['bending'] = integrated['membrane'], integrated['bending']
        if len(points) >= 5:
            fit = from_points([(x/t, s) for x, s in points])
            pm, pb = equivalent_membrane_bending(fit['coefficients'])
            out['fit'] = {'coefficients': fit['coefficients'], 'rms_error': fit['rms_error'], 'max_abs_error': fit['max_abs_error'],
                          'max_rel_error': fit['max_rel_error'], 'membrane': pm, 'bending': pb, 'notes': fit['notes']}
            out['equations'] += ['9B.3', '9B.4', '9B.5']
            out['notes'].append('Fourth-order fit (Eq. 9B.3, least squares, EDR-E12) with its equivalent membrane and bending stresses (Eqs. 9B.4/9B.5); '
                                'compare with the integrated values to judge the fit.')
        else:
            out['notes'].append('Fewer than five points: no fourth-order fit (Eq. 9B.3); the membrane and bending stresses are the Eq. 9B.1/9B.2 integrals.')
    else:
        coefficients = list(spec.coefficients)
        pm, pb = equivalent_membrane_bending(coefficients)
        im, ib = polynomial_integrals(coefficients)
        out.update(coefficients=coefficients, membrane=pm, bending=pb,
                   integrated={'membrane': im, 'bending': ib, 'equations': ['9B.1', '9B.2'], 'method': 'analytical integration of the polynomial'})
        out['equations'] += ['9B.3', '9B.4', '9B.5', '9B.1', '9B.2']
        out['notes'].append('Equivalent membrane and bending stresses by Eqs. 9B.4/9B.5; the analytical Eq. 9B.1/9B.2 integrals of the polynomial agree exactly.')
        out['samples'] = [[u/10, polynomial_value(coefficients, u/10)] for u in range(11)]
    if spec.net_section is not None:
        ns = spec.net_section
        coefficients = out.get('coefficients') or (out.get('fit') or {}).get('coefficients')
        if coefficients is None:
            raise ValueError('Eq. 9B.6 needs a fourth-order polynomial: enter coefficients or at least five points.')
        value = net_section_distribution(coefficients, ns.sigma5, ns.sigma6, ns.x_over_t, ns.xg, ns.yg, ns.inside_radius, t)
        out['net_section'] = {'sigma5': ns.sigma5, 'sigma6': ns.sigma6, 'x_over_t': ns.x_over_t, 'xg': ns.xg, 'yg': ns.yg,
                              'inside_radius': ns.inside_radius, 'value': value, 'equation': '9B.6',
                              'note': 'σ(x, xg, yg) for a circumferential crack with a net-section bending stress: the through-wall polynomial plus '
                                      'σ5·yg/(Ri + t) + σ6·xg/(Ri + t) at the entered position.'}
        out['equations'].append('9B.6')
    if spec.misalignment_rb is not None:
        out['misalignment'] = {'rb': spec.misalignment_rb, 'bending': misalignment_bending(out['membrane'], spec.misalignment_rb), 'equation': '9B.7',
                               'note': 'Bending from weld misalignment or out-of-roundness, σb = σm·Rb with Rb from Part 8 (an external dependency of the inventory).'}
        out['equations'].append('9B.7')
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Surface correction factors
# ---------------------------------------------------------------------------------------------------------------------
def shell_parameter(c, ri, t):
    """Eq. 9C.7: λ = 1.818c/√(Ri t)."""
    return 1.818*c/math.sqrt(ri*t)


def shell_parameter_depth(c, ri, a):
    """Eq. 9C.19: λa = 1.818c/√(Ri a)."""
    return 1.818*c/math.sqrt(ri*a)


def mt_cylinder_longitudinal(lam, method='fit'):
    """Eqs. 9C.8 (fit, recommended), 9C.9/9C.10 (approximate) and 9C.11 (upper bound)."""
    if method == 'fit':
        return folias_mt(lam)
    if method == 'approximate':
        return math.sqrt(1 + 0.3797*lam**2 - 0.001236*lam**4) if lam <= 9.1 else 0.01936*lam**2 + 3.3
    if method == 'upper_bound':
        return math.sqrt(1 + 0.4845*lam**2)
    raise ValueError(method)


def mt_cylinder_circumferential(lam):
    """Eq. 9C.14 (fit, recommended)."""
    return math.sqrt((1.0078 + 0.10368*lam**2 + 3.7894e-4*lam**4)/(1.0 + 0.021979*lam**2 + 1.5742e-6*lam**4))


def mt_sphere_approximate(lam):
    """Eq. 9C.16."""
    return math.sqrt(1 + 0.427*lam**2 + 0.00666*lam**3)


def ms_local(a_over_t, mt, c=LOCAL_C_DEFAULT):
    """Eq. 9C.17: Ms^L = (1 − C(a/t)/Mt)/(1 − C(a/t))."""
    if not 0 < c <= 1:
        raise ValueError('The Eq. 9C.17 area factor C lies in (0, 1]: 1.0 rectangular, 0.67 parabolic, 0.85 optimum fit.')
    if c*a_over_t >= 1:
        raise ValueError('Eq. 9C.17 is undefined for C·a/t ≥ 1.')
    return (1 - c*a_over_t/mt)/(1 - c*a_over_t)


def ms_net_section(a_over_t, mt_lambda_a, shape='rectangular'):
    """Eq. 9C.18 (rectangular crack area, recommended) or Eq. 9C.20 (equivalent elliptical area, a/t multiplied by π/4)."""
    factor = math.pi/4 if shape == 'elliptical' else 1.0
    r = factor*a_over_t
    return 1/(1 - r + r/mt_lambda_a)


def ms_net_section_areas(area, area_0, mt_lambda_a):
    """Eq. 9C.21: Ms^NS in terms of the crack area A and the reference area A0 for a non-uniform thickness profile."""
    if not 0 <= area < area_0:
        raise ValueError('Eq. 9C.21 needs 0 ≤ A < A0.')
    r = area/area_0
    return 1/(1 - r + r/mt_lambda_a)


def _general_mt(component, ri, t, lam):
    """Eqs. 9C.12/9C.13: Mt = G0 (membrane) and Gp (pressure) from the Annex 9B through-wall tables, at both surfaces."""
    out = {}
    for surface in ('inside', 'outside'):
        try:
            if component == 'sphere':
                g, _ = kstc_influence(surface, t/ri, lam)
            else:
                g, _ = influence(surface, t/ri, lam, 'longitudinal' if component == 'cylinder_longitudinal' else 'circumferential')
        except ValueError as exc:
            out[surface] = {'available': False, 'reason': str(exc)}
            continue
        out[surface] = {'available': True, 'mt_membrane': g.get('G0'), 'mt_pressure': g.get('Gp'),
                        'equations': ['9C.12'] + (['9C.13'] if 'Gp' in g else [])}
        if 'Gp' not in g:
            out[surface]['note'] = 'Gp is not tabulated for this family in the product (Tables 9B.8/9B.9 carry G0, G1, G5); the pressure form uses G0 with the crack-face pressure.'
    return out


def surface_correction(spec):
    """The 9C.2.3 block: through-wall Mt by every printed method for the component, and the surface-crack Ms methods when a depth is given."""
    ri, t, c = spec.inside_radius, spec.thickness, spec.half_length
    lam = shell_parameter(c, ri, t)
    component = spec.component
    out = {'component': component, 'lambda': lam, 'equations': ['9C.7'], 'notes': [], 'through_wall': {}}
    tw = out['through_wall']
    if component == 'cylinder_longitudinal':
        tw['fit'] = {'value': mt_cylinder_longitudinal(lam, 'fit'), 'equation': '9C.8', 'recommended': True}
        tw['approximate'] = {'value': mt_cylinder_longitudinal(lam, 'approximate'), 'equation': '9C.9' if lam <= 9.1 else '9C.10', 'recommended': False}
        tw['upper_bound'] = {'value': mt_cylinder_longitudinal(lam, 'upper_bound'), 'equation': '9C.11', 'recommended': False}
        out['equations'] += ['9C.8', '9C.9' if lam <= 9.1 else '9C.10', '9C.11']
    elif component == 'cylinder_circumferential':
        tw['fit'] = {'value': mt_cylinder_circumferential(lam), 'equation': '9C.14', 'recommended': True}
        out['equations'].append('9C.14')
    else:
        tw['fit'] = {'value': mt_sphere(lam), 'equation': '9C.15', 'recommended': True}
        tw['approximate'] = {'value': mt_sphere_approximate(lam), 'equation': '9C.16', 'recommended': False}
        out['equations'] += ['9C.15', '9C.16']
    tw['general'] = _general_mt(component, ri, t, lam)
    if any(v.get('available') for v in tw['general'].values()):
        out['equations'] += ['9C.12'] + (['9C.13'] if any(v.get('mt_pressure') is not None for v in tw['general'].values()) else [])
    out['mt'] = tw['fit']['value']
    out['notes'].append('The data fit (recommended for all assessments) is Mt; the approximate, upper-bound and general (G0/Gp) forms are shown for comparison. '
                        'The general form carries an Ri/t dependence that may be significant (9C.2.3.2).')
    if spec.depth is not None:
        a = spec.depth
        if a >= t:
            raise ValueError('The surface-crack correction needs a < t; use the through-wall factor for a = t.')
        a_over_t = a/t
        lam_a = shell_parameter_depth(c, ri, a)
        mt_a = {'cylinder_longitudinal': lambda l: mt_cylinder_longitudinal(l, 'fit'), 'cylinder_circumferential': mt_cylinder_circumferential,
                'sphere': mt_sphere}[component](lam_a)
        surface = {'a_over_t': a_over_t, 'lambda_a': lam_a, 'mt_lambda_a': mt_a, 'c_factor': spec.c_factor,
                   'local': {'value': ms_local(a_over_t, out['mt'], spec.c_factor), 'equation': '9C.17', 'basis': 'local ligament criteria (9C.22)'},
                   'net_section': {'value': ms_net_section(a_over_t, mt_a), 'equation': '9C.18', 'basis': 'net section collapse, recommended (9C.23)'},
                   'net_section_elliptical': {'value': ms_net_section(a_over_t, mt_a, 'elliptical'), 'equation': '9C.20',
                                              'basis': 'equivalent elliptical area (a/t multiplied by π/4), optional'},
                   'equations': ['9C.17', '9C.18', '9C.19', '9C.20', '9C.22', '9C.23']}
        if spec.crack_area is not None and spec.reference_area is not None:
            surface['net_section_areas'] = {'value': ms_net_section_areas(spec.crack_area, spec.reference_area, mt_a), 'equation': '9C.21',
                                            'basis': 'areas A/A0 for a non-uniform thickness profile'}
            surface['equations'].append('9C.21')
        surface['recommended'] = 'net_section'
        surface['ms'] = surface['net_section']['value']
        ratio = surface['local']['value']/surface['net_section']['value']
        surface['comparison'] = (f"Ms^L/Ms^NS = {ratio:.4g}; " + ('the two agree closely for a/t ≤ 0.5' if a_over_t <= 0.5 else
                                 'above a/t = 0.5 the local form exceeds the net-section form, adding conservatism to Kr and Lr') + ' (9C.2.3.3(c)).')
        out['surface'] = surface
        out['equations'] += surface['equations']
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Load ratio, failure regions and collapse
# ---------------------------------------------------------------------------------------------------------------------
def load_ratio(sigma_ref, yield_strength):
    """Eq. 9C.25: Lr = σref/σys."""
    return sigma_ref/yield_strength


def reference_stress_from_loads(load, yield_load, yield_strength):
    """Eqs. 9C.24/9C.26: Lr = P/Ply and σref = σys·P/Ply."""
    return yield_strength*load/yield_load


def zone_boundaries(lr_max):
    """Figure 9C.1 as read from the figure (EDR-C106): rays from the origin, the Zone 1/2 ray through the FAD curve at
    Lr = 0.32 and the Zone 2/3 ray through the curve at Lr(max)."""
    return {'zone_1_slope': fad_ordinate(ZONE_1_CROSSING)/ZONE_1_CROSSING, 'zone_1_crossing': ZONE_1_CROSSING,
            'zone_3_slope': fad_ordinate(lr_max)/lr_max, 'zone_3_crossing': lr_max}


def fad_zone(kr, lr, lr_max):
    """The Figure 9C.1 failure region of an assessment point and whether it lies in the acceptable region."""
    if kr < 0 or lr < 0:
        raise ValueError('Kr and Lr are non-negative.')
    b = zone_boundaries(lr_max)
    if lr == 0:
        zone = 1
    elif kr/lr >= b['zone_1_slope']:
        zone = 1
    elif kr/lr <= b['zone_3_slope']:
        zone = 3
    else:
        zone = 2
    acceptable = lr <= lr_max and kr <= fad_ordinate(lr)
    titles = {1: 'Zone 1 · fracture (elastic) controlled', 2: 'Zone 2 · fracture (elastic-plastic) and collapse controlled', 3: 'Zone 3 · collapse controlled'}
    return {'zone': zone, 'title': titles[zone], 'acceptable': acceptable, 'fad_ordinate': fad_ordinate(lr) if lr <= lr_max else None,
            'plasticity_enhancement': (1 - fad_ordinate(lr)) if lr <= lr_max else None, 'boundaries': b, 'figure': '9C.1'}


def collapse_type(solution):
    """9C.2.5.2(a): local, net-section (or Ms-dependent) collapse basis of a reference-stress solution in this product (EDR-C107)."""
    code = (solution or '').upper()
    if code.startswith('K'):
        code = 'R' + code[1:]
    if code not in COLLAPSE_TYPES:
        raise ValueError(f'No collapse classification for {solution!r}; the product\'s reference-stress solutions are {", ".join(sorted(COLLAPSE_TYPES))}.')
    kind, basis = COLLAPSE_TYPES[code]
    return {'solution': code, 'type': kind, 'basis': basis, 'clause': '9C.2.5.2(a)'}


def structural_cutoff(gross_collapse_load, cracked_section_collapse_load):
    """9C.2.5.4(b): the ratio of the gross collapse load away from the crack to the local or net-section collapse load at the crack is a
    maximum (cut-off) on Lr; it may be below 1."""
    if gross_collapse_load <= 0 or cracked_section_collapse_load <= 0:
        raise ValueError('Collapse loads are positive.')
    return gross_collapse_load/cracked_section_collapse_load


def collapse_block(spec):
    out = {'equations': [], 'notes': []}
    sigma_ref = spec.sigma_ref
    if sigma_ref is None and spec.load is not None and spec.yield_load is not None:
        sigma_ref = reference_stress_from_loads(spec.load, spec.yield_load, spec.yield_strength)
        out['load_ratio_from_loads'] = spec.load/spec.yield_load
        out['equations'] += ['9C.24', '9C.26']
    if sigma_ref is None:
        raise ValueError('Enter the reference stress, or the applied load and the yield load (9C.24/9C.26).')
    lr = load_ratio(sigma_ref, spec.yield_strength)
    out.update(sigma_ref=sigma_ref, yield_strength=spec.yield_strength, lr=lr, lr_max=spec.lr_max)
    out['equations'].append('9C.25')
    if spec.kr is not None:
        out['zone'] = fad_zone(spec.kr, lr, spec.lr_max)
        out['kr'] = spec.kr
    if spec.solution:
        out['collapse_type'] = collapse_type(spec.solution)
    if spec.gross_collapse_load is not None and spec.cracked_section_collapse_load is not None:
        cutoff = structural_cutoff(spec.gross_collapse_load, spec.cracked_section_collapse_load)
        out['structural_cutoff'] = {'value': cutoff, 'governs': cutoff < spec.lr_max, 'clause': '9C.2.5.4(b)',
                                    'note': ('The structural cut-off is below the material cut-off and restricts the diagram.' if cutoff < spec.lr_max else
                                             'The structural cut-off exceeds the material cut-off Lr(max); the material cut-off governs unless the application is '
                                             'displacement controlled (9C.2.5.4(b)).')}
        if lr > cutoff:
            out['notes'].append(f'Lr = {lr:.4g} exceeds the structural cut-off {cutoff:.4g}: gross collapse away from the crack governs.')
    out['notes'].append('The reference stress is a yield-load solution (Eq. 9C.26); a limit load follows by replacing σys with the flow stress (Annex 2E, 9C.2.4.2). '
                        'Local collapse solutions may be excessively conservative for redundant structures (9C.2.5.2(b)); the cut-off extension needs an analysis '
                        'that confirms containment of the plasticity.')
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Table 9B.1 and the stateless tool
# ---------------------------------------------------------------------------------------------------------------------
@lru_cache(maxsize=1)
def solution_index():
    """Table 9B.1 (PDF 578–581): component, crack geometry, loading, K solution and clause, R solution and clause."""
    filename, expected = TABLE_9B_1
    raw = Path(__file__).with_name('data').joinpath(filename).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('Table 9B.1 dataset integrity check failed.')
    data = json.loads(raw)
    data['sha256'] = expected
    return data


def stress_analysis(spec):
    out = {'stress_analysis_version': STRESS_ANALYSIS_VERSION, 'unit_system': spec.unit_system, 'profile': None, 'shell': None, 'collapse': None,
           'equations': [], 'notes': [], 'guidance': [{'clause': k, 'statement': v} for k, v in GUIDANCE.items()],
           'source_pdf_pages': [525, 526, 527, 528, 773, 774, 775, 776, 777, 778, 779, 780, 817]}
    if spec.profile is not None:
        out['profile'] = stress_profile(spec.profile)
        out['equations'] += out['profile']['equations']
    if spec.shell is not None:
        out['shell'] = surface_correction(spec.shell)
        out['equations'] += out['shell']['equations']
    if spec.collapse is not None:
        out['collapse'] = collapse_block(spec.collapse)
        out['equations'] += out['collapse']['equations']
    if out['profile'] is None and out['shell'] is None and out['collapse'] is None:
        raise ValueError('Enter a stress distribution, a shell geometry or a load-ratio block.')
    seen = []
    for e in out['equations']:
        if e not in seen:
            seen.append(e)
    out['equations'] = seen
    out['notes'].append('Stress analysis helpers of Annexes 9B.2 and 9C.2; the values feed the solution tools and the assessment, and nothing here evaluates acceptance.')
    return out
