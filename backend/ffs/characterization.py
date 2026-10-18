"""Part 9 flaw characterization for a single surface flaw (9.3.6.2, 9.3.6.3, 9.3.6.6 guidance).

Source: supplied 2021 PDF 462–466. Converts measured dimensions to the assessment
half-length c and depth a. Multiple-flaw interaction (9.3.6.5), branched networks
(9.3.6.4, user-drawn rectangle) and embedded flaws are not implemented.
"""
import math

REFERENCE_PAGES = {'9.3.6.2': [462, 463], '9.3.6.3': [463, 464], '9.3.6.6': [465, 466]}


def biaxiality(sigma1, sigma2):
    # Eq. 9.3: B = σ2/σ1 with σ1 ≥ σ2 and 0 ≤ B ≤ 1; only meaningful for σ1 > 0.
    if not sigma1 > 0:
        raise ValueError('Eq. 9.3 needs a positive maximum principal stress σ1.')
    if sigma2 > sigma1:
        raise ValueError('Eq. 9.3 requires σ1 ≥ σ2; enter the larger principal stress as σ1.')
    return max(sigma2, 0.0)/sigma1


def length_ratio(alpha_deg, b, plane):
    """c/cm from Eq. 9.1 (σ1 plane), 9.2 (σ2 plane) or 9.4 (σ2 ≤ 0)."""
    alpha = math.radians(alpha_deg)
    s, co = math.sin(alpha), math.cos(alpha)
    if plane == 'sigma1':
        return co**2 + (1-b)*s*co/2 + b**2*s**2, ('9.1' if b > 0 else '9.4')
    if b <= 0:
        raise ValueError('Eq. 9.2 (projection onto the σ2 plane) requires σ2 > 0; with σ2 ≤ 0 use the σ1 plane (Eq. 9.4).')
    return co**2/b**2 + (1-b)*s*co/(2*b**2) + s**2, '9.2'


def w_theta(theta_deg):
    # Eqs. 9.6/9.7; θ in degrees from the through-thickness normal (Figure 9.4).
    t = theta_deg
    value = (0.99999 + 1.0481e-5*t + 1.5471e-4*t**2 + 3.4141e-5*t**3 - 2.0688e-6*t**4
             + 4.4977e-8*t**5 - 4.5751e-10*t**6 + 1.8220e-12*t**7)
    return max(value, 1.0), value


def characterize(spec, thickness, unit):
    """Return the assessment c, a and an evidence record. Lengths are in the input unit."""
    record = {'clauses': [], 'equations': [], 'notes': [], 'source_pdf_pages': REFERENCE_PAGES}
    cm = spec.measured_length/2
    if spec.length_method == 'principal':
        c = cm
        record['clauses'].append('9.3.6.2')
        record['notes'].append('Flaw stated to be perpendicular to the maximum principal tensile stress: c = cm.')
    elif spec.length_method == 'option_1':
        c = cm
        record['clauses'].append('9.3.6.2(a)')
        record['notes'].append('Option 1: c = cm irrespective of orientation; the flaw plane is assumed normal to σ1.')
    else:
        b = biaxiality(spec.sigma1, spec.sigma2)
        ratio, equation = length_ratio(spec.alpha, b, spec.projection_plane)
        c = cm*ratio
        record.update(biaxiality=b, length_ratio=ratio)
        record['clauses'].append('9.3.6.2(b)')
        record['equations'] += ['9.3', equation]
        if spec.sigma2 <= 0:
            record['notes'].append('σ2 ≤ 0: Eq. 9.1 is applied with B = 0 (Eq. 9.4), as 9.3.6.2(b)(2)(iv) requires.')
    if spec.depth_method == 'measured':
        a = spec.measured_depth
        record['clauses'].append('9.3.6.3(b)')
        record['notes'].append('Flaw normal to the surface: a = am.')
    elif spec.depth_method == 'oblique':
        w, raw = w_theta(spec.theta)
        a = w*spec.measured_depth
        record.update(w=w, w_theta=raw)
        record['clauses'].append('9.3.6.3(b)')
        record['equations'] += ['9.6', '9.7']
    else:
        a = min(thickness, c)
        record['clauses'].append('9.3.6.3(a)(2)')
        record['equations'].append('9.5')
        record['notes'].append('Default surface-flaw depth a = min[t, c] (Eq. 9.5); the source permits a smaller depth only '
                               'when justified by service experience with the type of cracking observed.')
    record.update(measured_half_length=cm, half_length=c, depth=a, thickness=thickness, unit=unit, a_over_t=a/thickness)
    if a >= thickness:
        record['category'] = 'through_wall'
        record['notes'].append('a ≥ t: the flaw is characterized as through-wall (9.3.6.3(a)(1)). The assessment engine implements '
                               'surface flaws only; assess it with the stateless through-wall calculator (KCTCL, 9B.5.1/9C.5.1).')
    elif a/thickness > 0.8:
        record['category'] = 'recategorize'
        record['through_wall_half_length'] = c + (thickness - a)
        record['clauses'].append('9.3.6.6(b)(2)')
        record['equations'].append('9.10')
        record['notes'].append('a/t > 0.8: the surface flaw may be recategorized as through-wall with 2ct = 2cs + 2(t − as) '
                               '(Eq. 9.10). Surface solutions here are limited to a/t ≤ 0.8; assess the recategorized flaw with the stateless '
                               'through-wall calculator (KCTCL, 9B.5.1/9C.5.1).')
    else:
        record['category'] = 'surface'
    record['applicable'] = record['category'] == 'surface' and 0 < a <= c
    if c <= 0:
        record['notes'].append('The equivalent Mode I length is zero (flaw parallel to σ1 with no σ2 contribution); '
                               'no surface-flaw dimensions are produced.')
    elif record['category'] == 'surface' and a > c:
        record['notes'].append('a > c: the implemented cylinder solutions support a/c ≤ 1 only.')
    return record


def check_flaw_group(spec, unit_system):
    """9.3.6.5: the measured dimensions must be the selected resulting flaw of the recorded group."""
    from .multiple_flaws import evaluate_flaw_group
    if spec.length_method == 'option_2' or spec.depth_method != 'measured':
        raise ValueError('With a multiple-flaw group, characterize each flaw first (9.3.6.5(b)(1)) and enter the group with '
                         'the perpendicular or Option 1 length method and measured depth.')
    group = evaluate_flaw_group(spec.flaw_group.flaws, unit_system)
    if spec.flaw_group.selected >= len(group['groups']):
        raise ValueError('The selected multiple-flaw result does not exist.')
    chosen = group['groups'][spec.flaw_group.selected]
    if not (math.isclose(chosen['length'], spec.measured_length, rel_tol=1e-9, abs_tol=1e-12)
            and math.isclose(chosen['depth'], spec.measured_depth, rel_tol=1e-9, abs_tol=1e-12)):
        raise ValueError('The measured length and depth must equal the selected 9.3.6.5 resulting flaw '
                         f"(2c = {chosen['length']:.6g}, a = {chosen['depth']:.6g}).")
    return {**group, 'selected': spec.flaw_group.selected}


def evaluate_request(request):
    """Characterization record for a calculation request, compared with its entered a and c."""
    spec = request.characterization
    if spec is None:
        return None
    inputs = request.inputs
    group = check_flaw_group(spec, inputs.unit_system) if spec.flaw_group is not None else None
    record = characterize(spec, inputs.thickness, 'mm' if inputs.unit_system == 'SI' else 'in')
    record['source'] = spec.source
    if group is not None:
        record['multiple_flaws'] = group
        record['clauses'].insert(0, '9.3.6.5')
    record['matches_inputs'] = (math.isclose(record['half_length'], inputs.half_length, rel_tol=1e-9, abs_tol=1e-12)
                                and math.isclose(record['depth'], inputs.depth, rel_tol=1e-9, abs_tol=1e-12))
    return record
