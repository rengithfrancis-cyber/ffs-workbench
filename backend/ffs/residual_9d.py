"""Annex 9D residual stress profiles at welded joints.

Source: supplied 2021 PDF 822–833. Cylinder butt welds: 9D.6.1 (seam, stress perpendicular, Eq. 9D.22, attenuation
9D.23/9D.24), 9D.6.2 (seam, parallel, Eq. 9D.25, attenuation 9D.26/9D.27), 9D.5.1 (girth, perpendicular, Eqs. 9D.7–9D.9 by
heat input with attenuation 9D.10–9D.13) and 9D.5.2 (girth, parallel, Eqs. 9D.14–9D.19, attenuation 9D.20/9D.21); spheres
and heads 9D.7/9D.8 (the same equations, PDF 826–827); storage tanks 9D.9 (the seam equations for every course weld);
uniform PWHT values 9D.3/9D.4; effective yield 9D.1/9D.2; 9D.12 repair welds (Eqs. 9D.64/9D.65); 9D.10 corner joints at
nozzles (Eq. 9D.28 / 9D.36 with the set-in, set-on and reinforcing-pad attenuations, PDF 827–829) and 9D.10.4 piping branch
connections (Eqs. 9D.45–9D.48); 9D.11 full-penetration and fillet welds at a tee joint (main plate Eqs. 9D.49–9D.59, stay
plate Eqs. 9D.60–9D.63, PDF 831–832). Pressure-test reductions (9D.4.2) are not applied. Internally US units (psi, in).
"""
import math
from math import comb

PSI_PER_KSI = 1000.0
MPA_PER_PSI = 0.006894757293168361

# 0.99.77 (owner feedback round 2, F2-5b): the figures the 2021 Annex 9D clauses cite, transcribed from the supplied PDF (captions on
# PDF 843-858). The figures themselves are not reproduced; the record names them so the form and the report can refer the engineer to them.
FIGURES = {
    '9D.1': ('Weld Locations and Stress Directions in a Cylindrical Shell', 843),
    '9D.2': ('Residual Stress Through-Wall Distributions for Full Penetration Circumferential Welds in Piping and Pressure Vessel Cylindrical Shells', 844),
    '9D.3': ('Residual Stress Variation for Full Penetration Circumferential Welds in Piping and Pressure Vessel Cylindrical Shells with Distance from Weld Centerline', 845),
    '9D.4': ('Residual Stress Through-Wall Distributions for Full Penetration Longitudinal Welds in Piping and Pressure Vessel Cylindrical Shells', 846),
    '9D.5': ('Residual Stress Variation for Full Penetration Longitudinal Welds in Piping and Pressure Vessel Cylindrical Shells with Distance from Weld Centerline', 847),
    '9D.6': ('Weld Locations and Stress Directions in a Spherical Shell or Formed Head', 848),
    '9D.7': ('Corner Joint (Nozzle Attachment) Illustration and Stress Direction Definitions', 849),
    '9D.8': ('Corner Joint (Nozzle Attachment) Weld Locations', 850),
    '9D.9': ('Residual Stress Through-Wall Distributions for Corner Joint Weld Locations', 851),
    '9D.10': ('Variation of Stress Distribution Perpendicular to the Weld for Corner Joint Weld Locations with Distance from Weld Centerline', 852),
    '9D.11': ('Residual Stress Through-Wall Distributions for Piping Branch Connections', 853),
    '9D.12': ('Weld Locations and Stress Directions in a Tee Joint', 854),
    '9D.13': ('Residual Stress Through-Wall Distributions for Fillet Welds at a Tee Joint - Main Plate', 855),
    '9D.14': ('Residual Stress Through-Wall Distributions for Fillet Welds at a Tee Joint - Stay Plate', 856),
    '9D.15': ('Residual Stress Variation for Fillet Welds at a Tee Joint with Distance from Weld Centerline', 857),
    '9D.16': ('Residual Stress Through-Wall Distributions for Repair Welds', 858),
}


def figure_references(record):
    """The figures the clause of this Annex 9D record cites, each with its role: 9D.5.1 cites Figures 9D.1, 9D.2 and 9D.3; 9D.5.2 cites
    9D.3 (no distribution figure); 9D.6.1 cites 9D.4 and 9D.5; 9D.6.2 cites none beyond the weld-location figure; 9D.7 and 9D.8 cite
    Figure 9D.6 only; 9D.10.1-9D.10.3 cite 9D.7, 9D.8 (Weld Joints A, B, C), 9D.9 and, perpendicular to the weld, 9D.10; 9D.10.4 cites
    9D.11; 9D.11.1 cites 9D.12, 9D.13 and 9D.15; 9D.11.2 cites 9D.12, 9D.14 and 9D.15; 9D.12 cites 9D.16. The uniform PWHT values of
    9D.4.1 cite no distribution figure, so only the weld-location figure is kept for them."""
    weld, clause = record.get('weld'), record.get('clause') or ''
    pwht = record.get('condition') == 'pwht_uniform' or clause == '9D.4.1'
    refs = []

    def add(fid, role):
        title, page = FIGURES[fid]
        refs.append({'id': fid, 'title': title, 'pdf_page': page, 'role': role})
    if weld in ('longitudinal_seam', 'circumferential_girth'):
        shell = record.get('shell') or 'cylinder'
        add('9D.6' if shell == 'sphere' else '9D.1', 'weld locations and stress directions')
        if not pwht and shell != 'sphere':
            seam, perpendicular = weld == 'longitudinal_seam' or shell == 'storage_tank', record.get('direction') == 'perpendicular'
            if seam and perpendicular:
                add('9D.4', 'through-wall distribution, Eq. 9D.22'); add('9D.5', 'attenuation with distance from the weld centerline')
            elif not seam and perpendicular:
                add('9D.2', 'through-wall distributions by heat input'); add('9D.3', 'attenuation with distance from the weld centerline')
            elif not seam:
                add('9D.3', 'attenuation with distance from the weld centerline')
    elif weld == 'corner_joint':
        joint = 'A' if clause.startswith('9D.10.1') else 'B' if clause.startswith('9D.10.2') else 'C' if clause.startswith('9D.10.3') else None
        add('9D.7', 'corner joint illustration and stress directions'); add('9D.8', f'weld locations (Weld Joint {joint})' if joint else 'weld locations')
        if not pwht:
            add('9D.9', 'through-wall distributions for corner joint weld locations')
            if record.get('corner_direction') == 'perpendicular':
                add('9D.10', 'attenuation with distance from the weld centerline')
    elif weld == 'branch_connection':
        if not pwht:
            add('9D.11', 'through-wall distributions for piping branch connections')
    elif weld == 'tee_joint':
        add('9D.12', 'weld locations and stress directions in a tee joint')
        if not pwht:
            add('9D.14' if record.get('tee_member') == 'stay_plate' else '9D.13', 'through-wall distributions')
            add('9D.15', 'attenuation with distance from the weld centerline')
    elif weld == 'repair':
        add('9D.16', 'through-wall distributions for repair welds (repair depth tw)')
    return refs


def residual_yield(option, si):
    """9D.3.3: σys_r = σys + 69 MPa (SI) or + 10 ksi (US) unless actual yield is supplied; returns psi."""
    yield_psi = option.yield_strength/(MPA_PER_PSI if si else 1.0)
    if option.yield_basis == 'actual':
        return yield_psi, 'Actual yield strength supplied (9D.3.3).'
    if si:
        return yield_psi + 69/MPA_PER_PSI, 'Eq. 9D.1: σys_r = σys + 69 MPa.'
    return yield_psi + 10*PSI_PER_KSI, 'Eq. 9D.2: σys_r = σys + 10 ksi.'


def girth_inside_value(sigma_r, thickness_in):
    """Eqs. 9D.16–9D.19 with t* = t·Cul in mm (Cul = 25.4 for inches)."""
    t_star = thickness_in*25.4
    if t_star <= 15:
        return sigma_r, '9D.16', t_star
    if t_star <= 85:
        return sigma_r*(1.0-0.0143*(t_star-15)), '9D.17', t_star
    return 0.0, '9D.18', t_star


def attenuation(weld, width, distance, direction=None):
    """Linear attenuation with distance y from the weld centerline: seam perpendicular to 2.0w (9D.24); girth parallel
    (9D.21) and seam parallel (9D.27) to 1.5w."""
    if width is None:
        return 1.0, 'No distance recorded: full distribution used (no attenuation).'
    ratio = distance/width
    seam_perpendicular = weld == 'longitudinal_seam' and direction != 'parallel'
    end = 2.0 if seam_perpendicular else 1.5
    equation = '9D.24' if seam_perpendicular else ('9D.27' if weld == 'longitudinal_seam' else '9D.21')
    if ratio <= 1:
        return 1.0, f'y/w = {ratio:.6g} ≤ 1: full distribution.'
    if ratio >= end:
        return 0.0, f'y/w = {ratio:.6g} ≥ {end:g}: attenuated to zero ({equation}).'
    return (end-ratio)/(end-1), f'y/w = {ratio:.6g}: linear decrease to zero at {end:g}w ({equation}).'


def from_outside(coefficients):
    """Re-express Σ ci (x'/t)^i with x' measured from the outside surface as Σ dj (x/t)^j from the inside."""
    result = [0.0]*len(coefficients)
    for i, c in enumerate(coefficients):
        for j in range(i+1):
            result[j] += c*comb(i, j)*(-1)**j
    return result


def repair_stress(u, tw_over_t):
    """Eqs. 9D.64/9D.65 as a fraction of σys_r at x/t = u."""
    if u <= tw_over_t:
        return 1.0
    return (1.0 - u)/(1.0 - tw_over_t)


def fit_polynomial(samples, degree):
    """Least-squares polynomial of the given degree in u; returns b0..b_degree (normal equations, partial pivoting)."""
    n = degree + 1
    m = [[sum(u**(i+j) for u, _ in samples) for j in range(n)] + [sum(y*u**i for u, y in samples)] for i in range(n)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(m[r][col]))
        m[col], m[pivot] = m[pivot], m[col]
        for r in range(n):
            if r != col:
                f = m[r][col]/m[col][col]
                m[r] = [a - f*b for a, b in zip(m[r], m[col])]
    return [m[i][n]/m[i][i] for i in range(n)]


def fit_quartic(samples):
    """Least-squares fourth-order polynomial in u ∈ [0, 1]; returns b0..b4."""
    return fit_polynomial(samples, 4)


def membrane_bending(coefficients):
    """Statically equivalent membrane and bending stress of Σ σi (x/t)^i (Eqs. 9B.4/9B.5; bending in tension at x = 0)."""
    s = list(coefficients) + [0.0]*(5 - len(coefficients))
    return sum(v/(i+1) for i, v in enumerate(s)), -s[1]/2 - s[2]/2 - 9*s[3]/20 - 6*s[4]/15


def simpson(values, h):
    """Composite Simpson integral of equally spaced samples (even number of intervals)."""
    n = len(values) - 1
    return h/3*(values[0] + values[-1] + 4*sum(values[1:n:2]) + 2*sum(values[2:n-1:2]))


def fit_full_thickness(stress, label):
    """Fourth-order least-squares representation of stress(u), u = x/t over the whole thickness 0 ≤ u ≤ 1.

    The fit preserves the statically equivalent membrane and bending stress of the distribution (the least-squares residual is
    orthogonal to 1 and u), which is what membrane-and-bending stress intensity solutions use. Returns (coefficients, record)
    with the exact membrane/bending of the sampled distribution and the maximum deviation of the fit.
    """
    n = 400
    samples = [(k/n, stress(k/n)) for k in range(n + 1)]
    # Continuous least squares: Gram matrix ∫u^(i+j)du = 1/(i+j+1), right-hand side ∫y·u^i du by Simpson (exact for the
    # piecewise-linear 9D.11.1 distribution, whose break at x/t = 0.275 falls on a sample node), so the residual is orthogonal
    # to 1 and u and the fit carries the distribution's membrane and bending exactly.
    m = [[1/(i + j + 1) for j in range(5)] + [simpson([y*u**i for u, y in samples], 1/n)] for i in range(5)]
    for col in range(5):
        pivot = max(range(col, 5), key=lambda r: abs(m[r][col]))
        m[col], m[pivot] = m[pivot], m[col]
        for r in range(5):
            if r != col:
                f = m[r][col]/m[col][col]
                m[r] = [a - f*b_ for a, b_ in zip(m[r], m[col])]
    b = [m[i][5]/m[i][i] for i in range(5)]
    scale = max(abs(y) for _, y in samples) or 1.0
    error = max(abs(sum(bj*u**j for j, bj in enumerate(b)) - y) for u, y in samples)/scale
    pm = simpson([y for _, y in samples], 1/n)
    pb = 6*simpson([y*(0.5 - u) for u, y in samples], 1/n)
    return b, {'profile_fit': 'full_thickness', 'fit_max_error': error, 'fit_range_x_over_t': 1.0,
               'equivalent_membrane_psi': pm, 'equivalent_bending_psi': pb,
               'fit_note': f'Least-squares fourth-order fit of the {label} over the whole thickness; maximum deviation '
                           f'{error:.3%} of its peak. The fit preserves the equivalent membrane and bending stress (Eqs. 9B.4/9B.5).'}


def fit_crack_face(stress, a, fit, label):
    """Fourth-order representation Σ ci (x/t)^i of stress(u), u = x/t from the inside surface, over the crack face 0 ≤ u ≤ a.

    'uniform_upper_bound' uses the maximum over the crack face; 'crack_depth_fit' is a least-squares quartic in v = x/a
    (exact when the stress is uniform over the crack face). Returns (coefficients, record).
    """
    samples = [(k/400, stress(k/400*a)) for k in range(401)]
    peak = max(y for _, y in samples)
    if fit == 'uniform_upper_bound':
        return [peak, 0.0, 0.0, 0.0, 0.0], {
            'repair_fit': fit, 'fit_max_error': 0.0, 'fit_range_x_over_t': a,
            'fit_note': f'Uniform maximum of the {label} over the crack face 0 ≤ x ≤ a: an upper bound of the distribution there.'}
    if all(abs(y - samples[0][1]) <= 1e-12*max(1.0, abs(samples[0][1])) for _, y in samples):
        return [samples[0][1], 0.0, 0.0, 0.0, 0.0], {
            'repair_fit': fit, 'fit_max_error': 0.0, 'fit_range_x_over_t': a,
            'fit_note': f'The {label} is exactly uniform over the crack face 0 ≤ x ≤ a.'}
    b = fit_quartic(samples)
    scale = max(abs(y) for _, y in samples) or 1.0
    error = max(abs(sum(bj*v**j for j, bj in enumerate(b)) - y) for v, y in samples)/scale
    return [bj/a**j for j, bj in enumerate(b)], {
        'repair_fit': fit, 'fit_max_error': error, 'fit_range_x_over_t': a,
        'fit_note': f'Least-squares fourth-order fit of the {label} over the crack face 0 ≤ x ≤ a (a/t = {a:.6g}); maximum deviation '
                    f'{error:.3%} of its peak. The polynomial is not valid beyond x = a.'}


# 9D.10: quartic through-wall shapes as printed (local coordinate per each clause).
CORNER_PERPENDICULAR = (1.00, 0.0, -16.0, 32.0, -16.0)            # Eq. 9D.28, x from the side opposite the last pass
BRANCH_PERPENDICULAR = (0.97, 2.327, -24.125, 42.485, -21.087)    # Eq. 9D.45 (ferritic), x from the outside (fillet toe)
BRANCH_PARALLEL = (1.025, 3.478, -27.861, 45.788, -21.799)        # Eq. 9D.47 (ferritic), x from the outside


# 9D.5.1(b): girth weld, stress perpendicular to the weld seam (circumferential flaw), by linear heat input (Eqs. 9D.5/9D.6).
GIRTH_PERPENDICULAR = {'high': ((1.00, -0.22, -3.06, 1.88, 0.0), '9D.7'),
                       'medium': ((1.00, -4.43, 13.53, -16.93, 7.03), '9D.8'),
                       'low': ((1.00, -6.80, 24.30, -28.68, 11.18), '9D.9')}
HEAT_INPUT_NOTE = {'high': 'q/t > 120 J/mm² (77.4 kJ/in²), ferritic and austenitic welds',
                   'medium': '50 < q/t ≤ 120 J/mm² (32.3 < q/t ≤ 77.4 kJ/in²), ferritic welds',
                   'low': 'q/t ≤ 50 J/mm² (32.3 kJ/in²), ferritic and medium/low heat input austenitic welds; the conservative bound'}
TEE_BREAK = 0.275   # x/t where Eq. 9D.49 hands over to Eq. 9D.50

# 9D.13 (PDF 834–836): the conditions a welding simulation must meet before its distribution is used, stated with any
# simulation-based residual profile (0.98.14, EDR-C125). The product performs no simulation.
SIMULATION_GUIDANCE = [
    {'clause': '9D.13.1', 'statement': 'Any welding simulation applied to FFS employs established verification and validation guidance (reference [32]); '
                                       'verification of the mathematical model is always required.'},
    {'clause': '9D.13.1', 'statement': 'Simplified methods give the shape of the through-wall distribution and its attenuation; the trends are referenced to '
                                       'the nominal yield σys_r of this Annex, and simulation is not used to justify maximum values below σys_r without an '
                                       'accompanying experimental program.'},
    {'clause': '9D.13.1', 'statement': 'When the simplified method is used for trends only, enough validation is performed to show the results are suitable '
                                       '(comparison with published results or with the Annex distributions at common locations).'},
    {'clause': '9D.13.2(a)', 'statement': 'Two-dimensional axisymmetric or generalized plane-strain analysis, valid for trends.'},
    {'clause': '9D.13.2(b)', 'statement': 'Austenitic stainless material properties may be assumed irrespective of the actual material (conservative; no solid-state '
                                          'phase transformation).'},
    {'clause': '9D.13.2(c)', 'statement': 'Uniform assigned-temperature thermal analysis of each pass (preheat of several seconds, assigned temperature above melting).'},
    {'clause': '9D.13.2(d)', 'statement': 'A cutoff temperature, typically 0.8 Tm (K), above which stress and strain are not computed; the weld metal is stress-free '
                                          'at the cutoff and accumulated plastic strain is annealed there.'},
    {'clause': '9D.13.2(e)', 'statement': 'Isotropic hardening with annealing gives meaningful trends; a multiple-backstress kinematic model is the more accurate '
                                          'option; equivalent plastic strain is reset at the melting or cutoff temperature.'},
]


def tee_main_plate_values(sigma_r, thickness_in):
    """Eqs. 9D.51–9D.57: σi, σm, σo of the main-plate distribution by thickness band (t* = t·Cul in mm, Eq. 9D.19)."""
    t_star = thickness_in*25.4
    if t_star <= 6.35:
        return sigma_r, sigma_r, sigma_r, ['9D.51', '9D.52', '9D.55'], t_star
    if t_star <= 25.0:
        return (sigma_r, sigma_r*(1.340 - 0.0536*t_star), sigma_r*(1.170 - 0.0268*t_star),
                ['9D.51', '9D.53', '9D.56', '9D.19'], t_star)
    return sigma_r, 0.0, 0.5*sigma_r, ['9D.51', '9D.54', '9D.57'], t_star


def tee_main_plate_stress(u, sigma_i, sigma_m, sigma_o):
    """Eqs. 9D.49/9D.50 at x/t = u, x measured from the toe of the fillet weld."""
    if u <= TEE_BREAK:
        return sigma_i - 3.636*(sigma_i - sigma_m)*u
    return sigma_m + (sigma_o - sigma_m)*(1.379*u - 0.379)


def tee_stay_plate_beta(thickness_in):
    """Eqs. 9D.61–9D.63: the stay-plate shape parameter β by thickness (t* in mm)."""
    t_star = thickness_in*25.4
    if t_star <= 6.35:
        return 0.0, '9D.61', t_star
    if t_star <= 25.0:
        return 0.0536*t_star - 0.340, '9D.62', t_star
    return 1.0, '9D.63', t_star


def tee_attenuation(distance, thickness_in):
    """9D.58/9D.59: full distribution to 1.5t from the plate face, linear to zero at 2.0t."""
    if distance is None:
        return 1.0, 'No distance recorded: full distribution used (no attenuation).', []
    y, t = distance, thickness_in
    if y <= 1.5*t:
        return 1.0, f'y = {y:g} ≤ 1.5t = {1.5*t:g}: full distribution (9D.58).', ['9D.58']
    if y >= 2.0*t:
        return 0.0, f'y = {y:g} ≥ 2.0t = {2*t:g}: attenuated to zero (9D.59).', ['9D.59']
    return (2.0*t - y)/(0.5*t), f'y = {y:g} between 1.5t and 2.0t: linear decrease to zero at 2.0t (9D.59).', ['9D.58', '9D.59']


def girth_perpendicular_attenuation(width, distance, mean_radius_in, thickness_in):
    """9D.5.1(c): full to 1.0w (9D.10); t > 9.525 mm linear to zero at 2√(rt) (9D.11); t ≤ 9.525 mm linear to −0.5σ at
    2.0w (9D.12) then to zero at 2√(rt) (9D.13). For spheres r is the chord radius rc (9D.7.1(b))."""
    if width is None:
        return 1.0, 'No distance recorded: full distribution used (no attenuation).', []
    if mean_radius_in is None:
        raise ValueError('The 9D.5.1(c) attenuation needs the mean radius r (rc for a sphere) for the end 2√(rt).')
    y, w = distance, width
    end = 2.0*math.sqrt(mean_radius_in*thickness_in)
    if y <= w:
        return 1.0, f'y = {y:g} ≤ w = {w:g}: full distribution (9D.10).', ['9D.10']
    if thickness_in*25.4 > 9.525:
        if y >= end or end <= w:
            return 0.0, f'y = {y:g} ≥ 2√(rt) = {end:g}: attenuated to zero (9D.11).', ['9D.11']
        return (end - y)/(end - w), f'y = {y:g} between w and 2√(rt) = {end:g}: linear decrease to zero (9D.11).', ['9D.11']
    if y <= 2*w:
        return 1.0 - 1.5*(y - w)/w, f'y = {y:g} between w and 2w (t ≤ 9.525 mm): linear to −0.5σʳ at 2w, a stress reversal (9D.12).', ['9D.12']
    if y >= end or end <= 2*w:
        return 0.0, f'y = {y:g} ≥ 2√(rt) = {end:g}: attenuated to zero (9D.13).', ['9D.13']
    return -0.5*(end - y)/(end - 2*w), f'y = {y:g} between 2w and 2√(rt) = {end:g}: from −0.5σʳ to zero, a stress reversal (9D.13).', ['9D.13']


# Table 9D.1 (kJ/in, PDF 841) and 9D.1M (J/mm, PDF 842): heat input by welding process, (ferritic average, ferritic upper bound,
# stainless average, stainless upper bound). Used when the welding procedure is unknown (9D.5.1(a)).
TABLE_9D_1 = {'US': {'SMAW': (28.7, 46.7, 23.9, 33.8), 'SAW': (31.0, 49.3, 27.4, 48.8), 'GTAW': (12.7, 25.4, 12.7, 24.0), 'GMAW': (9.9, 18.3, 9.9, 18.3)},
              'SI': {'SMAW': (1130, 1840, 940, 1330), 'SAW': (1220, 1940, 1080, 1920), 'GTAW': (500, 1000, 500, 944), 'GMAW': (390, 720, 390, 720)}}


def table_9d_1(process, material, bound, si):
    """Heat input q from Table 9D.1/9D.1M for the process, material family and bound (average or upper bound)."""
    row = TABLE_9D_1['SI' if si else 'US'][process]
    index = (0 if material == 'ferritic' else 2) + (1 if bound == 'upper_bound' else 0)
    return row[index]


def heat_input_class(option, thickness_in, si):
    """9D.5.1(a): the heat-input class from the entered class, q, or I·V/u (Eqs. 9D.5/9D.6); returns (class, record)."""
    material = option.weld_material or 'ferritic'
    record = {'weld_material': material}
    if option.heat_input_rate is None and option.arc_current is None and option.welding_process is None:
        record.update(heat_input_basis='class entered by the user (Table 9D.1 when the procedure is unknown)')
        return option.heat_input, record
    if option.welding_process is not None:
        bound = option.heat_input_bound or 'average'
        q = table_9d_1(option.welding_process, material, bound, si)
        record.update(heat_input_rate=q, welding_process=option.welding_process, heat_input_bound=bound,
                      heat_input_basis=f'q from Table {"9D.1M" if si else "9D.1"} for {option.welding_process} ({bound.replace("_", " ")}, {material}); '
                                       'welding procedure unknown (9D.5.1(a))')
    elif option.heat_input_rate is not None:
        q = option.heat_input_rate                                              # J/mm (SI) or kJ/in (US)
        record.update(heat_input_rate=q, heat_input_basis='q entered directly')
    elif si:
        q = option.arc_current*option.arc_voltage/option.travel_speed           # Eq. 9D.5: A·V/(mm/s) = J/mm
        record.update(heat_input_rate=q, heat_input_equation='9D.5', heat_input_basis='q = I·V/u from the welding parameters')
    else:
        q = 0.06*option.arc_current*option.arc_voltage/option.travel_speed      # Eq. 9D.6: kJ/in with in/min
        record.update(heat_input_rate=q, heat_input_equation='9D.6', heat_input_basis='q = 0.06·I·V/u from the welding parameters')
    t = thickness_in*25.4 if si else thickness_in                               # mm or in
    ratio = q/t                                                                 # J/mm² or kJ/in²
    high, low = (120.0, 50.0) if si else (77.4, 32.3)
    record.update(heat_input_per_thickness=ratio, heat_input_unit='J/mm' if si else 'kJ/in',
                  heat_input_thresholds={'high_above': high, 'low_at_or_below': low, 'unit': 'J/mm²' if si else 'kJ/in²'})
    if ratio > high:
        cls = 'high'
    elif ratio > low:
        cls = 'low' if material == 'austenitic' else 'medium'
        if material == 'austenitic':
            record['heat_input_note'] = 'Medium heat input in an austenitic stainless weld takes the low-heat-input distribution (9D.5.1(b)(2)).'
    else:
        cls = 'low'
    if option.heat_input is not None and option.heat_input != cls:
        record['heat_input_note'] = (record.get('heat_input_note', '') + f' The entered class "{option.heat_input}" is replaced by the computed class "{cls}".').strip()
    return cls, record


def butt_weld_clause(shell, weld, direction):
    """Clause and flaw orientation for a seam or girth butt weld (9D.5/9D.6; spheres 9D.7/9D.8; storage tanks 9D.9)."""
    seam = weld == 'longitudinal_seam'
    perpendicular = direction == 'perpendicular'
    if shell == 'sphere':
        clause = {(True, True): '9D.8.1 (→ 9D.6.1)', (True, False): '9D.8.2 (→ 9D.6.2)',
                  (False, True): '9D.7.1 (→ 9D.5.1)', (False, False): '9D.7.2 (→ 9D.5.2)'}[(seam, perpendicular)]
        flaw = 'meridional' if seam == perpendicular else 'circumferential'
        return clause, flaw
    flaw = 'longitudinal' if seam == perpendicular else 'circumferential'
    if shell == 'storage_tank':
        return '9D.9 (→ ' + ('9D.6.1' if perpendicular else '9D.6.2') + ')', flaw
    return {(True, True): '9D.6.1', (True, False): '9D.6.2', (False, True): '9D.5.1', (False, False): '9D.5.2'}[(seam, perpendicular)], flaw


def corner_ls_factor(rs_over_ts):
    """Eqs. 9D.31-9D.33: the shell attenuation end Ls as a multiple of ts."""
    if rs_over_ts <= 5:
        return 6.0, '9D.31'
    if rs_over_ts <= 100:
        return 6.237 - 0.0474*rs_over_ts, '9D.32'
    return 1.5, '9D.33'


def corner_attenuation(option, member_thickness_in):
    """The 9D.10 attenuation with distance y past the reference surface: full to s1, linear to zero at s2.

    Perpendicular: shell 1.0ts -> Ls (9D.29-9D.33, needs rs/ts); set-in nozzle 1.0ts -> 1.5ts (9D.34/9D.35);
    set-on nozzle 1.0tn -> 6.0tn (9D.41/9D.42); reinforcing pad 1.0w -> 2.0w (9D.43/9D.44).
    Parallel: shell and nozzle 1.0ts -> 1.5ts (9D.37-9D.40). Returns (scale, note, equations).
    """
    y = option.distance
    if y is None:
        return 1.0, 'No distance recorded: full distribution used (no attenuation).', []
    perpendicular = option.corner_direction == 'perpendicular'
    ts = option.corner_shell_thickness or member_thickness_in
    if perpendicular and option.corner_joint == 'pad_fillet':
        w = option.weld_width
        s1, s2, eqs, basis = w, 2*w, ['9D.43', '9D.44'], f'w = {w:g}'
    elif not perpendicular:
        eqs = ['9D.37', '9D.38'] if option.corner_member == 'shell' else ['9D.39', '9D.40']
        s1, s2, basis = ts, 1.5*ts, f'ts = {ts:g}'
    elif option.corner_member == 'shell':
        ls, ls_eq = corner_ls_factor((option.corner_shell_radius or 0)/ts)
        s1, s2, eqs, basis = ts, ls*ts, ['9D.29', '9D.30', ls_eq], f'ts = {ts:g}, Ls = {ls:g}ts ({ls_eq})'
    elif option.corner_joint == 'set_on':
        tn = member_thickness_in
        s1, s2, eqs, basis = tn, 6*tn, ['9D.41', '9D.42'], f'tn = {tn:g}'
    else:
        s1, s2, eqs, basis = ts, 1.5*ts, ['9D.34', '9D.35'], f'ts = {ts:g}'
    if y <= s1:
        return 1.0, f'y = {y:g} ≤ {s1:g} ({basis}): full distribution ({eqs[0]}).', eqs
    if y >= s2:
        return 0.0, f'y = {y:g} ≥ {s2:g} ({basis}): attenuated to zero ({eqs[1]}).', eqs
    return (s2 - y)/(s2 - s1), f'y = {y:g} between {s1:g} and {s2:g} ({basis}): linear decrease to zero ({eqs[1]}).', eqs


def corner_profile(option, sigma_r, thickness_in):
    """9D.10 corner-joint or 9D.10.4 branch-connection through-wall distribution with its attenuation.

    Returns coefficients in the clause's natural inside-referenced frame and a record; the caller applies the
    reference-surface flip. Branch distributions are printed from the outside surface and are re-expressed here.
    """
    perpendicular = option.corner_direction == 'perpendicular'
    record = {'corner_direction': option.corner_direction, 'corner_joint': option.corner_joint,
              'corner_member': option.corner_member}
    if option.weld == 'branch_connection':
        record['branch_material'] = option.branch_material
        if option.branch_material == 'austenitic':
            base = [sigma_r, 0.0, 0.0, 0.0, 0.0]
            eq = '9D.46' if perpendicular else '9D.48'
        else:
            base = [sigma_r*v for v in (BRANCH_PERPENDICULAR if perpendicular else BRANCH_PARALLEL)]
            base = from_outside(base)
            eq = '9D.45' if perpendicular else '9D.47'
        clause = '9D.10.4.1' if perpendicular else '9D.10.4.2'
        datum = 'x printed from the toe of the fillet weld (the outside surface); re-expressed from the inside surface here.'
    elif perpendicular:
        base = [sigma_r*v for v in CORNER_PERPENDICULAR]
        eq, clause = '9D.28', {'set_in': '9D.10.1.1', 'set_on': '9D.10.2.1', 'pad_fillet': '9D.10.3.1'}[option.corner_joint]
        datum = 'x measured from the side opposite the widest weld groove or last pass (typically the inside surface).'
    else:
        base = [sigma_r, 0.0, 0.0, 0.0, 0.0]
        eq, clause = '9D.36', {'set_in': '9D.10.1.2', 'set_on': '9D.10.2.2', 'pad_fillet': '9D.10.3.2'}[option.corner_joint]
        datum = 'Uniform at the effective yield; coordinate independent.'
    scale, note, att_eqs = corner_attenuation(option, thickness_in)
    record.update(equations=[eq, *att_eqs], clause=clause, datum_note=datum, attenuation=scale, attenuation_note=note)
    if option.corner_joint == 'pad_fillet':
        record['pad_note'] = ('9D.10.3.1(b): the total residual stress under the pad is the sum of the attenuated corner-joint '
                              '(Weld Joint A or B) and pad fillet-weld (Weld Joint C) contributions; this profile is the selected '
                              'contribution only. The 9D.11 tee-joint alternative for shells thicker than 25.4 mm is not applied.')
    return [scale*v for v in base], record


def as_welded_original(option, sigma_r, thickness_in):
    """Original as-welded seam (9D.22) or girth (9D.14–9D.19) distribution in its own reference coordinate."""
    if option.original_weld == 'longitudinal_seam':
        return [sigma_r*v for v in (1.230, -9.269, 17.641, -8.660, 0.0)], ['9D.22'], '9D.6.1'
    inside, equation, _ = girth_inside_value(sigma_r, thickness_in)
    return [inside, sigma_r-inside, 0.0, 0.0, 0.0], ['9D.14', '9D.15', equation, '9D.19'], '9D.5.2'


def repair_profile(option, sigma_r, thickness_in, depth_in, repair_depth_in):
    """9D.12 profile over the crack face (inside-surface flaw). Returns (coefficients, record)."""
    tw, a = repair_depth_in/thickness_in, depth_in/thickness_in
    if tw > 1:
        raise ValueError('The repair depth tw cannot exceed the wall thickness t (9D.12.3: partial-thickness repairs).')
    fit = option.repair_fit or 'crack_depth_fit'
    basis = option.repair_basis or 'repair_dominant'
    repair_inside = option.reference_surface == 'inside'
    record = {'tw_over_t': tw, 'a_over_t': a, 'repair_basis': basis, 'repair_side': option.reference_surface}
    if basis == 'repair_dominant':
        if not repair_inside:
            raise ValueError('The 9D.12 repair profile is referenced from the last repair pass; for a flaw on the opposite side, '
                             'select the original distribution modified by yield over the repair depth (9D.12.1(a)).')
        coefficients, detail = fit_crack_face(lambda u: sigma_r*repair_stress(u, tw), a, fit, 'Eq. 9D.64/9D.65 profile')
        record.update(equations=['9D.64', '9D.65'], **detail)
        return coefficients, record
    original, equations, clause = as_welded_original(option, sigma_r, thickness_in)
    original_inside = (option.original_reference_surface or 'inside') == 'inside'
    if not original_inside:
        original = from_outside(original)
    in_repair = (lambda u: u <= tw) if repair_inside else (lambda u: u >= 1.0 - tw)
    # Interpretation (EDR): "modified by yield over the repair depth" taken as the upper envelope max(original, σys_r).
    combined = lambda u: max(sum(c*u**i for i, c in enumerate(original)), sigma_r) if in_repair(u) else sum(c*u**i for i, c in enumerate(original))
    coefficients, detail = fit_crack_face(combined, a, fit, 'original distribution modified by yield over the repair depth')
    record.update(equations=['9D.12.1(a)', *equations], original_clause=clause,
                  original_reference_surface=option.original_reference_surface or 'inside',
                  modification='max(original, σys_r) over the repair depth (project reading of "modified by yield")', **detail)
    return coefficients, record


def annex_9d_profile(option, thickness_in, si, depth_in=None, length_factor=1.0):
    """The Annex 9D coefficients and record; 0.99.77 adds the figures the clause cites (figure_references)."""
    vector, record = _annex_9d_profile(option, thickness_in, si, depth_in, length_factor)
    record['figures'] = figure_references(record)
    return vector, record


def _annex_9d_profile(option, thickness_in, si, depth_in=None, length_factor=1.0):
    sigma_r, yield_equation = residual_yield(option, si)
    record = {'weld': option.weld, 'condition': option.condition, 'yield_basis': option.yield_basis,
              'yield_equation': yield_equation, 'reference_surface': option.reference_surface,
              'source_pdf_pages': [822, 823, 824, 825, 826]}
    if option.weld in ('corner_joint', 'branch_connection'):
        if option.condition == 'pwht_uniform':
            factor, equation = (0.2, '9D.3 (perpendicular to the weld seam)') if option.corner_direction == 'perpendicular' else (0.3, '9D.4 (parallel to the weld seam)')
            base = [factor*sigma_r, 0.0, 0.0, 0.0, 0.0]
            record.update(equations=[equation], clause='9D.4.1', corner_direction=option.corner_direction,
                          attenuation=1.0, attenuation_note='Uniform PWHT value; 9D.4.1 states no attenuation, so none is applied.',
                          residual_yield_psi=sigma_r, source_pdf_pages=[822, 823, 824, 827, 828, 829, 830])
            if option.reference_surface == 'outside':
                base = from_outside(base)
            return base, record
        base, detail = corner_profile(option, sigma_r, thickness_in)
        record.update(source_pdf_pages=[827, 828, 829, 830], residual_yield_psi=sigma_r, **detail)
        if option.reference_surface == 'outside':
            base = from_outside(base)
        return base, record
    if option.weld == 'repair':
        base, detail = repair_profile(option, sigma_r, thickness_in, depth_in, option.repair_depth/length_factor)
        record.update(clause='9D.12.1', source_pdf_pages=[822, 823, 824, 825, 833], **detail)
        if option.weld_width is None:
            scale, note = 1.0, 'No distance recorded: full distribution used (no attenuation).'
        else:
            scale, note = attenuation(option.original_weld, option.weld_width, option.distance)
            note += f' Attenuation follows the original {option.original_weld.replace("_", " ")} (9D.12.1(b)).'
        record.update(attenuation=scale, attenuation_note=note, residual_yield_psi=sigma_r,
                      reference_note=('x is measured from the surface of the last repair pass, which is the cracked surface (9D.12.1(a)).'
                                      if detail['repair_basis'] == 'repair_dominant' else
                                      'The flaw is at the inside surface; the repair zone is at the '+option.reference_surface+' surface.'))
        return [scale*v for v in base], record
    direction = option.direction or ('perpendicular' if option.weld in ('longitudinal_seam', 'tee_joint') else 'parallel')
    record['direction'] = direction
    if option.weld == 'tee_joint':
        return tee_profile(option, record, sigma_r, thickness_in, depth_in, direction)
    shell = option.shell or 'cylinder'
    clause, flaw = butt_weld_clause(shell, option.weld, direction)
    record.update(shell=shell, flaw_orientation=flaw, source_pdf_pages=[822, 823, 824, 825, 826] + ([827] if shell == 'sphere' else []))
    seam_equations = option.weld == 'longitudinal_seam' or shell == 'storage_tank'
    if option.condition == 'pwht_uniform':
        factor, equation = (0.2, '9D.3 (perpendicular to the weld seam)') if direction == 'perpendicular' else (0.3, '9D.4 (parallel to the weld seam)')
        base = [factor*sigma_r, 0.0, 0.0, 0.0, 0.0]
        record.update(equations=[equation], clause='9D.4.1', as_welded_clause=clause)
        scale, note = 1.0, 'Uniform PWHT value; 9D.4.1 states no attenuation, so none is applied.'
    elif seam_equations and direction == 'perpendicular':
        base = [sigma_r*v for v in (1.230, -9.269, 17.641, -8.660, 0.0)]
        record.update(equations=['9D.22'], clause=clause)
        scale, note = attenuation('longitudinal_seam', option.weld_width, option.distance, direction)
    elif seam_equations:
        base = [sigma_r, 0.0, 0.0, 0.0, 0.0]
        record.update(equations=['9D.25'], clause=clause)
        scale, note = attenuation('longitudinal_seam', option.weld_width, option.distance, direction)
    elif direction == 'perpendicular':
        cls, heat = heat_input_class(option, thickness_in, si)
        coefficients, equation = GIRTH_PERPENDICULAR[cls]
        base = [sigma_r*v for v in coefficients]
        record.update(equations=[equation] + (['9D.5' if si else '9D.6'] if heat.get('heat_input_equation') else []), clause=clause,
                      heat_input=cls, heat_input_class_note=HEAT_INPUT_NOTE[cls], **heat)
        scale, note, att_eqs = girth_perpendicular_attenuation(option.weld_width, option.distance, option.mean_radius/length_factor if option.mean_radius else None, thickness_in)
        record['equations'] += att_eqs
    else:
        inside, equation, t_star = girth_inside_value(sigma_r, thickness_in)
        base = [inside, sigma_r-inside, 0.0, 0.0, 0.0]
        record.update(equations=['9D.14', '9D.15', equation, '9D.19'], clause=clause, t_star_mm=t_star,
                      inside_value=inside, outside_value=sigma_r)
        scale, note = attenuation(option.weld, option.weld_width, option.distance, direction)
    if option.reference_surface == 'outside':
        base = from_outside(base)
    record.update(attenuation=scale, attenuation_note=note, residual_yield_psi=sigma_r)
    return [scale*v for v in base], record


def tee_profile(option, record, sigma_r, thickness_in, depth_in, direction):
    """9D.11: main plate (Eqs. 9D.49–9D.57, two-piece linear, fitted) or stay plate (Eqs. 9D.60–9D.63, quartic), x from the
    fillet-weld toe. The same distribution applies perpendicular and parallel to the weld (9D.11.1.2, 9D.11.2.2)."""
    member = option.tee_member or 'main_plate'
    clause = {('main_plate', 'perpendicular'): '9D.11.1.1', ('main_plate', 'parallel'): '9D.11.1.2',
              ('stay_plate', 'perpendicular'): '9D.11.2.1', ('stay_plate', 'parallel'): '9D.11.2.2'}[(member, direction)]
    record.update(tee_member=member, clause=clause, source_pdf_pages=[822, 823, 824, 831, 832], residual_yield_psi=sigma_r,
                  datum_note='x measured from the toe of the fillet weld (the surface carrying the toe); applies from the base of '
                             'the stay plate to 1.5t into the main plate (9D.11.1.1(a)).')
    if option.condition == 'pwht_uniform':
        factor, equation = (0.2, '9D.3 (perpendicular to the weld seam)') if direction == 'perpendicular' else (0.3, '9D.4 (parallel to the weld seam)')
        base = [factor*sigma_r, 0.0, 0.0, 0.0, 0.0]
        record.update(equations=[equation], as_welded_clause=clause, clause='9D.4.1', attenuation=1.0,
                      attenuation_note='Uniform PWHT value; 9D.4.1 states no attenuation, so none is applied.')
        return (from_outside(base) if option.reference_surface == 'outside' else base), record
    scale, note, att_eqs = tee_attenuation(option.distance, thickness_in)
    if member == 'stay_plate':
        beta, equation, t_star = tee_stay_plate_beta(thickness_in)
        base = [sigma_r, 0.0, -16.0*beta*sigma_r, 32.0*beta*sigma_r, -16.0*beta*sigma_r]
        record.update(equations=['9D.60', equation, '9D.19'] + att_eqs, beta=beta, t_star_mm=t_star,
                      attenuation=scale, attenuation_note=note)
        if option.reference_surface == 'outside':
            base = from_outside(base)
        return [scale*v for v in base], record
    sigma_i, sigma_m, sigma_o = tee_main_plate_values(sigma_r, thickness_in)[:3]
    equations, t_star = tee_main_plate_values(sigma_r, thickness_in)[3:]
    datum = lambda u: tee_main_plate_stress(u, sigma_i, sigma_m, sigma_o)
    stress = (lambda u: datum(1.0 - u)) if option.reference_surface == 'outside' else datum
    fit = option.profile_fit or 'full_thickness'
    if fit == 'crack_face':
        if depth_in is None:
            raise ValueError('A crack-face fit needs the crack depth.')
        base, detail = fit_crack_face(stress, depth_in/thickness_in, 'crack_depth_fit', 'Eq. 9D.49/9D.50 distribution')
        detail.pop('repair_fit'); detail['profile_fit'] = 'crack_face'
    else:
        base, detail = fit_full_thickness(stress, 'Eq. 9D.49/9D.50 distribution')
    record.update(equations=['9D.49', '9D.50'] + equations + att_eqs, t_star_mm=t_star, break_x_over_t=TEE_BREAK,
                  sigma_i_psi=sigma_i, sigma_m_psi=sigma_m, sigma_o_psi=sigma_o,
                  attenuation=scale, attenuation_note=note, **detail)
    return [scale*v for v in base], record
